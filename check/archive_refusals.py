"""Shows that archive_test.py refuses bad archives: python3 check/archive_refusals.py GOOD_ARCHIVE [RUNNER...]

Makes broken copies of a good archive in a temporary folder. Each must be refused for its own reason.
RUNNER is the command that runs the program when this machine can't, such as an emulator."""
import contextlib
import hashlib
import io
import stat
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

import archive_test


def write(path, files, link=None):
    """Packs (name, bytes) pairs as they are. `link` names one entry to store as a link to LICENSE."""
    if path.suffix == ".zip":
        with zipfile.ZipFile(path, "w") as z:
            for name, data in files:
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK if name == link else stat.S_IFREG | 0o755) << 16
                z.writestr(info, b"LICENSE" if name == link else data)
    else:
        with tarfile.open(path, "w:gz") as t:
            for name, data in files:
                info = tarfile.TarInfo(name)
                info.mode = 0o755
                if name == link:
                    info.type, info.linkname = tarfile.SYMTYPE, "LICENSE"
                    t.addfile(info)
                else:
                    info.size = len(data)
                    t.addfile(info, io.BytesIO(data))


def add_sum(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_name(path.name + ".sha256").write_bytes(f"{digest}  {path.name}\n".encode())


def main():
    good, runner = Path(sys.argv[1]), sys.argv[2:]
    files = [(name, data) for name, data, _ in archive_test.entries(good)]
    program = next(name for name, _ in files if name.startswith("angiogram"))

    def swap(target, change):
        return [(name, change(data) if name == target else data) for name, data in files]

    cases = [
        ("a missing notices file", "wrong files", [f for f in files if f[0] != "THIRD_PARTY_NOTICES"], None),
        ("an extra file", "wrong files", [*files, ("extra", b"x")], None),
        ("a file twice", "wrong files", [*files, ("LICENSE", b"x")], None),
        ("a path out of the folder", "wrong files", [*files, ("../extra", b"x")], None),
        ("an absolute path", "wrong files", [*files, ("/tmp/extra", b"x")], None),
        ("a link", "not a plain file", files, "THIRD_PARTY_NOTICES"),
        ("a changed license", "differs", swap("LICENSE", lambda d: d + b"x"), None),
        ("another kind of program", "another system", swap(program, lambda d: b"#!/bin/sh\n" + d), None),
    ]
    if "linux" in good.name:
        cases.append(("a program for a newer glibc", "needs glibc 2.99",
                      swap(program, lambda d: d.replace(b"GLIBC_2.34\0", b"GLIBC_2.99\0")), None))

    failed = 0
    with tempfile.TemporaryDirectory(prefix="angiogram-refusals-") as made:
        bad = Path(made) / good.name

        def expect(what, reason, bad=bad):
            nonlocal failed
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    archive_test.test_archive(bad, [runner])
                got = "accepted"
            except archive_test.Refused as why:
                got = str(why)
            ok = reason in got
            failed += not ok
            print(f"  {'refused' if ok else 'NOT REFUSED AS EXPECTED'}: {what}" + ("" if ok else f" ({got})"))

        bad.write_bytes(good.read_bytes())
        expect("no .sha256 file", "no .sha256")
        add_sum(bad)
        broken = bytearray(good.read_bytes())
        broken[len(broken) // 2] ^= 1
        bad.write_bytes(broken)
        expect("one changed byte", "SHA-256 does not match")
        for what, reason, content, link in cases:
            write(bad, content, link)
            add_sum(bad)
            expect(what, reason)
        version = archive_test.NAME.fullmatch(good.name)[1]
        renamed = bad.with_name(good.name.replace(version, "99.0.0"))
        renamed.write_bytes(good.read_bytes())
        add_sum(renamed)
        expect("a program that prints something else", "ended with 0 and printed", renamed)
    sys.exit(f"{failed} bad archives got through" if failed else 0)


if __name__ == "__main__":
    main()
