"""Tests a finished archive: python3 check/archive_test.py ARCHIVE [--runner COMMAND]...

Checks the .sha256 file beside it and what is inside, then unpacks it in a clean folder and runs
the program on a small project, with no Blood, no Clang and nothing else on the PATH.
--runner puts a command in front of the program, such as an emulator or an older ld.so."""
import argparse
import hashlib
import os
import re
import shlex
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTS = ["LICENSE", "README.md", "THIRD_PARTY_NOTICES"]
NAME = re.compile(r"angiogram-(\d+\.\d+\.\d+)-(linux-x86_64|linux-arm64|macos-arm64|windows-x86_64)\.(?:tar\.gz|zip)")
OLDEST_GLIBC = (2, 34)
WINDOWS = os.name == "nt"

PROJECT = {
    ".gitignore": "build/\n",
    "build/out.py": "def ignored(): pass\n",
    "app.py": "from src.store import load\n\ndef main():\n    return load('a')\n",
    "src/store.py": "class Store:\n    def get(self, key):\n        return key\n\ndef load(path):\n    return Store()\n",
    "web/cart.ts": "export interface Item { id: string }\nexport const total = (items: Item[]): number => items.length\n",
    "server.go": "package main\n\ntype Server struct{}\n\nfunc (s *Server) Run() error { return nil }\n",
}
TAGS = """app.py:3:main
server.go:3:Server
server.go:5:Run
src/store.py:1:Store
src/store.py:2:get
src/store.py:5:load
web/cart.ts:1:Item
web/cart.ts:2:total
"""
MAP = """# 4 of 4 source files, most used first. Numbers are lines.
src/store.py (used by 1)
  1: class Store
  2:   def get(self, key)
  5: def load(path)
app.py
  uses: src/store.py
  3: def main()
server.go
  3: type Server struct{}
  5: func (s *Server) Run() error
web/cart.ts
  1: interface Item
  2: const total = (items: Item[]): number
"""


class Refused(Exception):
    """The archive is not fit to hand out."""


def need(ok, why):
    if not ok:
        raise Refused(why)


def text_at(data, at):
    return data[at:data.index(b"\0", at)].decode()


def entries(archive):
    """The files in the archive as (name, bytes, may be run). Nothing is written to disk."""
    found = []
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            for i in z.infolist():
                need(not i.is_dir() and not stat.S_ISLNK(i.external_attr >> 16), f"not a plain file: {i.filename}")
                found.append((i.filename, z.read(i), True))
    else:
        with tarfile.open(archive, "r:gz") as t:
            for m in t:
                need(m.isreg(), f"not a plain file: {m.name}")
                found.append((m.name, t.extractfile(m).read(), bool(m.mode & 0o111)))
    return found


def glibc_needs(elf):
    """Every symbol version a 64-bit little-endian ELF program asks its libraries for."""
    table, = struct.unpack_from("<Q", elf, 40)
    size, count = struct.unpack_from("<HH", elf, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", elf, table + k * size) for k in range(count)]
    versions = []
    for s in sections:
        if s[1] != 0x6FFFFFFE:  # SHT_GNU_verneed
            continue
        names, at = sections[s[6]][4], s[4]
        while True:
            _, aux_count, _, aux, following = struct.unpack_from("<HHIII", elf, at)
            aux += at
            for _ in range(aux_count):
                _, _, _, name, step = struct.unpack_from("<IHHII", elf, aux)
                versions.append(text_at(elf, names + name))
                aux += step
            if following == 0:
                break
            at += following
    return versions


def check_elf(data, machine):
    need(data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", data, 18)[0] == machine,
         "the program is for another system or processor")
    versions = glibc_needs(data)
    need(versions, "the program names no glibc version")
    newest = (0,)
    for v in versions:
        number = re.fullmatch(r"GLIBC_(\d+(?:\.\d+)+)", v)
        need(number, f"the program needs {v}, which older systems refuse")
        newest = max(newest, tuple(int(n) for n in number[1].split(".")))
    shown = ".".join(map(str, newest))
    need(newest <= OLDEST_GLIBC, f"the program needs glibc {shown}, newer than {'.'.join(map(str, OLDEST_GLIBC))}")
    print(f"  needs glibc {shown} or newer")


def check_macho(data):
    need(data[:8] == struct.pack("<II", 0xFEEDFACF, 0x0100000C), "the program is for another system or processor")


def dll_imports(pe):
    """The DLLs a 64-bit Windows program names in its import table."""
    head = struct.unpack_from("<I", pe, 60)[0]
    count, = struct.unpack_from("<H", pe, head + 6)
    optional, = struct.unpack_from("<H", pe, head + 20)
    sections = [struct.unpack_from("<IIII", pe, head + 24 + optional + k * 40 + 8) for k in range(count)]

    def offset(rva):
        for size, start, raw_size, raw in sections:
            if start <= rva < start + max(size, raw_size):
                return raw + rva - start
        raise Refused("the program has a broken import table")

    table, = struct.unpack_from("<I", pe, head + 24 + 120)
    names = []
    at = offset(table) if table else None
    while at is not None:
        name, = struct.unpack_from("<I", pe, at + 12)
        if name == 0:
            break
        names.append(text_at(pe, offset(name)))
        at += 20
    return names


def check_pe(data):
    ok = data[:2] == b"MZ"
    if ok:
        head = struct.unpack_from("<I", data, 60)[0]
        ok = data[head:head + 6] == b"PE\0\0\x64\x86" and data[head + 24:head + 26] == b"\x0b\x02"
    need(ok, "the program is for another system or processor")
    print("  needs these DLLs: " + ", ".join(sorted(dll_imports(data), key=str.lower)))


def check_program(system, data):
    if system == "linux-x86_64":
        check_elf(data, 62)
    elif system == "linux-arm64":
        check_elf(data, 183)
    elif system == "macos-arm64":
        check_macho(data)
    else:
        check_pe(data)


def make_project(folder):
    for name, text in PROJECT.items():
        path = folder / "project" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
    (folder / "project/.git").mkdir()  # .gitignore counts only inside a repository
    if not WINDOWS:  # making a link needs extra rights there
        (folder / "outside").mkdir()
        (folder / "outside/secret.py").write_text("def secret(): pass\n")
        (folder / "project/link").symlink_to(folder / "outside")
        (folder / "project/src/linked.py").symlink_to(folder / "outside/secret.py")
    return folder / "project"


def run_program(files, program, version, runner):
    with tempfile.TemporaryDirectory(prefix="angiogram-test-") as made:
        clean = Path(made).resolve()
        for name in ("unpacked", "home", "nothing"):
            (clean / name).mkdir()
        for name, data, runs in files:
            (clean / "unpacked" / name).write_bytes(data)
            (clean / "unpacked" / name).chmod(0o755 if runs else 0o644)
        env = {"PATH": str(clean / "nothing"), "HOME": str(clean / "home"), "USERPROFILE": str(clean / "home")}
        if WINDOWS:
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        project = make_project(clean)
        for args, wanted in ((["--version"], version + "\n"), ([str(project), "--tags"], TAGS), ([str(project)], MAP)):
            command = [*runner, str(clean / "unpacked" / program), *args]
            done = subprocess.run(command, cwd=clean, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            need(done.returncode == 0 and done.stdout == wanted.encode() and done.stderr == b"",
                 f"{' '.join(command)} ended with {done.returncode} and printed:\n"
                 f"{done.stdout.decode(errors='replace')}{done.stderr.decode(errors='replace')}\nwanted:\n{wanted}")


def test_archive(archive, runners):
    named = NAME.fullmatch(archive.name)
    need(named, f"unexpected archive name: {archive.name}")
    version, system = named[1], named[2]
    print(archive.name)
    need(archive.is_file(), "there is no such archive")
    sums = archive.with_name(archive.name + ".sha256")
    need(sums.is_file(), "there is no .sha256 file beside it")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    need(sums.read_bytes() == f"{digest}  {archive.name}\n".encode(), "the SHA-256 does not match")

    program = "angiogram.exe" if system.startswith("windows") else "angiogram"
    files = entries(archive)
    names = sorted(name for name, _, _ in files)
    need(names == sorted([program, *TEXTS]), f"wrong files inside: {', '.join(names)}")
    for name, data, runs in files:
        if name == program:
            need(runs, "the program is not marked as one that can be run")
            check_program(system, data)
        else:
            need(data == (ROOT / name).read_bytes(), f"{name} differs from the one in the repository")
    for runner in runners or [[]]:
        run_program(files, program, version, runner)
        print("  runs on a small project" + (f" with {shlex.join(runner)}" if runner else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("archive", type=Path)
    p.add_argument("--runner", action="append", type=shlex.split, default=[], metavar="COMMAND")
    a = p.parse_args()
    try:
        test_archive(a.archive, a.runner)
    except Refused as why:
        sys.exit(f"refused: {why}")
    print("ok")


if __name__ == "__main__":
    main()
