#!/usr/bin/env python3
"""How often the map lists a file that a real change edited, with and without --focus.

    check/focus.py ./angiogram path/to/clone [more clones]

For each recent commit, the map is made from the parent commit, with the commit's
subject as the task, at 2,000 tokens. Subjects are written after the work, so they
are kinder than a real request. The clones are left as they are.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

SOURCE = (".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".rb", ".php", ".kt", ".swift", ".cs")
ASIDE = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e|fixtures|testdata|vendor|third_party|docs?|examples?)/"
                   r"|\.test\.|\.spec\.|_test\.|(^|/)test_|conftest")
CHORE = re.compile(r"(?i)^(chore|build|ci|style|docs|test)\b|bump|release|^merge|typo|lint|format|changelog|version")
WANTED = 60


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace",
                          check=True).stdout


def changes(repo):
    """Recent commits that edit 1 to 6 source files, as (parent, task, files)."""
    found = 0
    for line in git(repo, "log", "--no-merges", "--format=%H%x09%P%x09%s").splitlines():
        commit, parent, subject = line.split("\t", 2)
        if not parent or CHORE.search(subject):
            continue
        task = re.sub(r"^\w+(\([^)]*\))?!?:\s*|\(?#\d+\)?", "", subject).strip()
        if len(task.split()) < 4:
            continue
        try:
            edited = git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=M", parent, commit)
        except subprocess.CalledProcessError:
            return  # the end of a shallow clone
        files = {f for f in edited.splitlines() if f.endswith(SOURCE) and not ASIDE.search(f)}
        if 1 <= len(files) <= 6:
            yield parent, task, files
            found += 1
            if found == WANTED:
                return


def listed(angiogram, folder, *args):
    out = subprocess.run([angiogram, folder, "-t", "2000", *args], capture_output=True, text=True,
                         errors="replace", check=True).stdout
    return {re.sub(r" \(used by \d+\)$", "", line) for line in out.splitlines()
            if line and not line.startswith(("#", " ", "+"))}


def measure(angiogram, repo, tree):
    hits = {"without": 0, "with": 0}
    total = 0
    for parent, task, files in changes(repo):
        git(tree, "checkout", "-q", "-f", parent)
        hits["without"] += bool(files & listed(angiogram, tree))
        hits["with"] += bool(files & listed(angiogram, tree, "--focus", task))
        total += 1
    share = {k: round(100 * v / total) if total else 0 for k, v in hits.items()}
    print(f"{pathlib.Path(repo).name}: {total} changes, without --focus {share['without']}%,"
          f" with it {share['with']}%", flush=True)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    angiogram = str(pathlib.Path(sys.argv[1]).resolve())
    for repo in sys.argv[2:]:
        with tempfile.TemporaryDirectory() as scratch:
            tree = str(pathlib.Path(scratch) / "tree")
            git(repo, "worktree", "add", "-q", "--detach", tree, "HEAD")
            try:
                measure(angiogram, repo, tree)
            finally:
                git(repo, "worktree", "remove", "--force", tree)


if __name__ == "__main__":
    main()
