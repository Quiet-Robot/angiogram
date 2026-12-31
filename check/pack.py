"""Builds, tests and packs angiogram: python3 check/pack.py OUT_FOLDER [--system linux-arm64] [--tools FOLDER]

Runs `blood check`, `blood lint` and all tests, builds the program, makes one archive with a .sha256
file beside it and tests that archive. It installs and uploads nothing.

On an Apple Silicon Mac it needs macOS 15, the Xcode Command Line Tools and the Blood version named in
package.blood:  python3 check/pack.py dist
On Linux it also needs Clang 16 and lld. --tools is the folder that check/linux_tools.sh filled: with it
the program also runs on the oldest glibc and processor, and x86-64 can build and test for arm64."""
import argparse
import hashlib
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

from archive_test import ROOT, TEXTS

HOSTS = {
    ("Linux", "x86_64"): "linux-x86_64",
    ("Linux", "aarch64"): "linux-arm64",
    ("Darwin", "arm64"): "macos-arm64",
    ("Windows", "AMD64"): "windows-x86_64",
}
# Follows make_cc in tools/build-linux-tarballs.sh of Blood 0.0.26. Blood packs relocations, which
# needs glibc 2.36. The last flag turns that off, so that the program starts on 2.34. The file's name
# must not start with "clang", or Blood links in another way.
LINUX_CC = """#!/bin/sh
probe_v=0; probe_only=1; skip_next=0
for a in "$@"; do
    if [ "$skip_next" = 1 ]; then skip_next=0; continue; fi
    case $a in
        -E|--version|-dumpmachine) exec {clang} "$@" ;;
        -c|-S) exec {clang} {compile} "$@" ;;
        -v) probe_v=1 ;;
        --target=*) ;;
        --target|-target) skip_next=1 ;;
        *) probe_only=0 ;;
    esac
done
if [ "$probe_v" = 1 ] && [ "$probe_only" = 1 ]; then exec {clang} "$@"; fi
exec {clang} {link} "$@" -fuse-ld=lld -Wl,-z,nopack-relative-relocs
"""


def run(*command, env=None):
    print("$ " + shlex.join(map(str, command)), flush=True)
    done = subprocess.run(command, cwd=ROOT, env=env)
    if done.returncode != 0:
        sys.exit(f"failed with {done.returncode}: {shlex.join(map(str, command))}")


def output(*command):
    return subprocess.run(command, cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def manifest(key):
    return re.search(rf'^\s*{key}: "([^"]+)"', (ROOT / "package.blood").read_text(), re.M)[1]


def check_blood(host):
    """The right Blood is installed, and THIRD_PARTY_NOTICES holds its license files word for word."""
    blood = shutil.which("blood")
    if not blood:
        sys.exit("Blood is not on the PATH. README.md says how to install it.")
    wanted = manifest("toolchain")
    found = output("blood", "--version").decode().split()[1]
    if found != wanted:
        sys.exit(f"this needs Blood {wanted}, not {found}")
    folder = Path(blood).resolve().parent
    if host == "windows-x86_64":
        folder = folder.parent
    notices = (ROOT / "THIRD_PARTY_NOTICES").read_bytes()
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
        if (folder / name).read_bytes().replace(b"\r\n", b"\n") not in notices:
            sys.exit(f"THIRD_PARTY_NOTICES does not hold Blood's {name} word for word")


def arm64_runner(tools, libraries, *options):
    return [str(tools / "qemu/usr/bin/qemu-aarch64-static"), *options, "-L", str(tools / libraries)]


def build(system, work, tools, cross):
    """Builds the program for `system`, for any processor of its kind on Linux and Windows."""
    folder = work / system
    folder.mkdir()
    program = folder / ("angiogram.exe" if system.startswith("windows") else "angiogram")
    env = {k: v for k, v in os.environ.items() if k not in ("BLOOD_CPU", "MACOSX_DEPLOYMENT_TARGET")}
    env["BLOOD_OBJ_CACHE"] = "0"
    target = []
    if system.startswith("linux"):
        clang = shutil.which("clang")
        if not clang:
            sys.exit("clang is not on the PATH")
        compile_flags = "-mno-avx -mno-avx2 -mno-bmi -mno-bmi2" if system == "linux-x86_64" else ""
        link = compile_flags
        if cross:
            libc = tools / "arm64/usr/aarch64-linux-gnu/lib"
            gcc = tools / "arm64/usr/lib/gcc-cross/aarch64-linux-gnu/12"
            link = shlex.join([f"-B{gcc}", f"-B{libc}", f"-L{gcc}", f"-L{libc}"])
            target = ["--target", "aarch64-unknown-linux-gnu"]
        cc = folder / "cc-for-angiogram"
        cc.write_text(LINUX_CC.format(clang=shlex.quote(clang), compile=compile_flags, link=link))
        cc.chmod(0o755)
        env.update(BLOOD_CC=str(cc), BLOOD_CPU="generic")
    elif system == "windows-x86_64":
        env["BLOOD_CPU"] = "x86-64"
    run("blood", "--db", str(folder / "db"), "build", *target, "-o", str(program), env=env)
    return program


def test_arm64_code(work, tools):
    """The tests with the arm64 Blood, in its own interpreter, on an emulated arm64 processor.

    That interpreter can't read files. The tests that do are tagged "files" and look at this
    repository, not at the program, so they run with the x86-64 Blood only."""
    home = work / "home"
    packages = Path.home() / ".cache/blood/v1/pkgs"  # `blood check` has just filled it
    if packages.is_dir():
        shutil.copytree(packages, home / ".cache/blood/v1/pkgs", symlinks=True)
    home.mkdir(exist_ok=True)
    run(*arm64_runner(tools, "arm64/usr/aarch64-linux-gnu"), str(tools / "blood-arm64/blood"), "--db", str(work / "db-arm64"),
        "test", "--all-reaching", "--engine", "vm", "--skip-tag", "files", env={**os.environ, "HOME": str(home)})


def compare(program, runner, other):
    for args in (["--tags"], []):
        if output(*runner, str(program), str(ROOT), *args) != output(str(other), str(ROOT), *args):
            sys.exit(f"the arm64 and x86-64 programs print different things on this repository {args}")
    print("the arm64 and x86-64 programs print the same on this repository")


def pack(system, program, work):
    """The archive and its .sha256 file, in the `work` folder until they are tested."""
    kind = "zip" if system.startswith("windows") else "tar.gz"
    archive = work / f"angiogram-{manifest('version')}-{system}.{kind}"
    files = [program, *(ROOT / name for name in TEXTS)]
    if kind == "zip":
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.name)
    else:
        with tarfile.open(archive, "w:gz", format=tarfile.USTAR_FORMAT) as t:
            for f in files:
                info = t.gettarinfo(str(f), f.name)
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                info.mode = 0o755 if f == program else 0o644
                with f.open("rb") as data:
                    t.addfile(info, data)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    sums = archive.with_name(archive.name + ".sha256")
    sums.write_bytes(f"{digest}  {archive.name}\n".encode())
    return archive, sums


def runners_for(system, tools, cross):
    """The commands to run the finished program with. An empty one runs it directly."""
    if cross:
        return [arm64_runner(tools, "arm64/usr/aarch64-linux-gnu"), arm64_runner(tools, "glibc-2.34-arm64", "-cpu", "cortex-a53")]
    if system == "linux-x86_64" and tools:
        old = tools / "glibc-2.34-amd64/lib/x86_64-linux-gnu"
        return [[], [str(old / "ld-linux-x86-64.so.2"), "--library-path", str(old)],
                [str(tools / "qemu/usr/bin/qemu-x86_64-static"), "-cpu", "qemu64"]]
    return [[]]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path)
    p.add_argument("--system", choices=sorted(HOSTS.values()))
    p.add_argument("--tools", type=lambda s: Path(s).resolve())
    a = p.parse_args()
    host = HOSTS.get((platform.system(), platform.machine()))
    if not host:
        sys.exit(f"Blood has no compiler for {platform.system()} {platform.machine()}")
    system = a.system or host
    cross = (host, system) == ("linux-x86_64", "linux-arm64")
    if system != host and not cross:
        sys.exit(f"{system} can't be built on {host}")
    if cross and not a.tools:
        sys.exit("building for arm64 on x86-64 needs --tools, see check/linux_tools.sh")
    if host == "macos-arm64" and int(platform.mac_ver()[0].split(".")[0]) < 15:
        sys.exit("programs built by Blood need macOS 15 or newer")
    a.out.mkdir(parents=True, exist_ok=True)
    out = a.out.resolve()

    check_blood(host)
    run("blood", "check")
    run("blood", "lint")
    with tempfile.TemporaryDirectory(prefix="angiogram-pack-") as made:
        work = Path(made).resolve()
        run("blood", "test", "--all-reaching")
        if cross:
            test_arm64_code(work, a.tools)
        program = build(system, work, a.tools, cross)
        runners = runners_for(system, a.tools, cross)
        if cross:
            compare(program, runners[0], build(host, work, a.tools, False))
        archive, sums = pack(system, program, work)
        options = [f"--runner={shlex.join(r)}" for r in runners]
        run(sys.executable, str(ROOT / "check/archive_test.py"), str(archive), *options)
        run(sys.executable, str(ROOT / "check/archive_refusals.py"), str(archive), *runners[0])
        digest = sums.read_text().split()[0]
        for f in (archive, sums):
            shutil.copyfile(f, out / f.name)

    print(f"\nBuilt and tested on {platform.platform()}")
    print("Passed: blood check, blood lint, all tests, the test of the archive")
    print(out / archive.name)
    print("SHA-256 " + digest)


if __name__ == "__main__":
    main()
