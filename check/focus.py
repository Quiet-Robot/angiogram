#!/usr/bin/env python3
"""How often the map lists a file that a real change edited, with and without --focus.

    check/focus.py ./angiogram --cases check/focus_cases/tuning.json --clones DIR [PROJECT ...]
    check/focus.py ./angiogram path/to/clone [more clones]

The first form repeats the numbers in the README: it fetches each project of a case
file into DIR, outside this repository, and checks the stored changes. The second
form takes the recent commits of a clone instead, and leaves the clone as it is.

For each change, the map is made from the parent commit, with the commit's subject
as the task, at 2,000 tokens. Subjects are written after the work, so they are
kinder than a real request.

"detail" counts a change when an edited file is shown with at least one of its
definitions. "named" also counts one that is only named by its path. "words" is the
same map with the files ordered by a plain count of the task's words instead.

    --fetch-only   only fetch the commits of the cases
    --misses       also print each change whose files are not listed
"""
import argparse
import json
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
TOKENS = 2000

# What the plain word count needs: the extensions that angiogram does not read, and the words that say nothing.
NOT_CODE = set("""md mdx markdown rst txt adoc org tex html htm xhtml xml xsl svg css scss sass less styl json jsonc
json5 jsonl ndjson yaml yml toml ini cfg conf env properties plist lock sum mod csv tsv log diff patch map po pot
pem crt key snap out golden expected ipynb xcstrings strings resx csproj vcxproj sln iml pbxproj storyboard xib
editorconfig gitignore gitattributes gitmodules npmrc license png jpg jpeg gif webp ico icns bmp tiff avif heic
psd pdf zip gz tgz bz2 xz zst 7z rar tar jar war class o a so dylib dll exe lib pdb wasm bin dat db sqlite woff
woff2 ttf otf eot mp3 mp4 mov avi mkv webm wav flac ogg pyc pyo node keystore der p12""".split())
COMMON = set("""the a an and or of to in on for with from is are be it its this that when not no add adds fix fixes
make makes use uses using into as at by can do does only new now all one so if we our out up more less was were has
have should will than then""".split())
WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+")


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace",
                          check=True).stdout


def history(repo):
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


def fetch(clones, name, project):
    """A clone under `clones` that holds every parent commit the cases need."""
    repo = pathlib.Path(clones) / name
    if not (repo / ".git").exists():
        repo.mkdir(parents=True, exist_ok=True)
        git(str(repo), "init", "-q")
        git(str(repo), "remote", "add", "origin", project["url"])
    missing = []
    for parent in sorted({c["parent"] for c in project["changes"]}):
        have = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", parent + "^{commit}"],
                              capture_output=True)
        if have.returncode != 0:
            missing.append(parent)
    if missing:
        git(str(repo), "fetch", "-q", "--depth", "1", "--no-tags", "origin", *missing)
    return str(repo)


def output(angiogram, folder, *args):
    return subprocess.run([angiogram, folder, *args], capture_output=True, check=True).stdout


def parsed(text):
    """The files of a map, as (those shown with definitions, all those listed)."""
    detail, named = set(), set()
    current, by_path = None, False
    for line in text.split("\n"):
        if line.startswith("# ") and line.endswith("by path only:"):
            current, by_path = None, True
        elif re.match(r"  +\d+: ", line):
            if current:
                detail.add(current)
        elif line and not line.startswith(("#", " ", "+")):
            path = line if by_path else re.sub(r" \(used by \d+\)$", "", line)
            named.add(path)
            current = None if by_path else path
    return detail, named


def stem(word):
    for end in ("ing", "ers", "ies", "ed", "er", "s"):
        if len(word) > len(end) + 2 and word.endswith(end) and not (end == "s" and word[-2] == "s"):
            word = word[:-len(end)] + ("y" if end == "ies" else "")
            break
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def words(text):
    return [stem(w.lower()) for w in WORD.findall(text) if len(w) > 1]


def code_files(tree):
    for path in git(tree, "ls-files", "-z").split("\0"):
        name = path.rsplit("/", 1)[-1]
        if not path or "." not in name or name.rsplit(".", 1)[1].lower() in NOT_CODE or path.endswith(".min.js"):
            continue
        if any(part.startswith(".") for part in path.split("/")):
            continue
        file = pathlib.Path(tree) / path
        if file.is_symlink() or not file.is_file() or file.stat().st_size > 1_000_000:
            continue
        data = file.read_bytes()
        if b"\0" not in data[:1024]:
            yield path, data.decode("utf-8", "replace")


def by_words(angiogram, tree, task):
    """The same map, but with the files ordered by how often they say the task's words."""
    wanted = set(words(task)) - {stem(w) for w in COMMON}
    # Every file's part of the map, as angiogram writes it for this task, and the usual order for ties.
    whole = output(angiogram, tree, "-t", "0", "--focus", task).decode("utf-8", "replace")
    head, blocks, current = [], {}, None
    for line in (part + "\n" for part in whole.split("\n") if part):
        if line.startswith("#"):
            head.append(line)
        elif line.startswith((" ", "+")):
            blocks[current] += line
        else:
            current = re.sub(r" \(used by \d+\)$", "", line.rstrip("\n"))
            blocks[current] = line
    usual = output(angiogram, tree, "-t", "0").decode("utf-8", "replace")
    place = {re.sub(r" \(used by \d+\)$", "", line): n for n, line in enumerate(usual.split("\n"))
             if line and not line.startswith(("#", " ", "+"))}
    count = {path: sum(w in wanted for w in words(text) + words(path.rsplit(".", 1)[0]))
             for path, text in code_files(tree)}
    for path in blocks:
        count.setdefault(path, 0)
    order = sorted((p for p in count if count[p] or p in blocks),
                   key=lambda p: (-count[p], place.get(p, len(place)), p))

    size = len("".join(head).encode())
    text, shown = "".join(head), 0
    for path in order:
        part = blocks.get(path, path + "\n")
        if (size + len(part.encode())) // 4 > TOKENS // 4 * 3:
            break
        size += len(part.encode())
        text += part
        shown += 1
    title = "# More files, by path only:\n"
    size += len(title)
    for n, path in enumerate(order[shown:]):
        size += len(path.encode()) + 1
        if size // 4 > TOKENS:
            break
        text += (title if n == 0 else "") + path + "\n"
    return text


def measure(angiogram, name, tree, changes, misses):
    counts = dict.fromkeys(("without_detail", "without_named", "detail", "named", "words_detail", "words_named"), 0)
    total, largest = 0, 0
    for parent, task, files in changes:
        git(tree, "checkout", "-q", "-f", parent)
        usual = output(angiogram, tree, "-t", str(TOKENS))
        focused = output(angiogram, tree, "-t", str(TOKENS), "--focus", task)
        largest = max(largest, len(focused) // 4)
        for key, text in (("without_", usual.decode("utf-8", "replace")),
                          ("", focused.decode("utf-8", "replace")),
                          ("words_", by_words(angiogram, tree, task))):
            detail, named = parsed(text)
            counts[key + "detail"] += bool(files & detail)
            counts[key + "named"] += bool(files & named)
            if misses and key == "" and not files & detail:
                where = "named only" if files & named else "missed"
                print(f"  {where}: {name} {parent[:10]} {task!r} {sorted(files)}", flush=True)
        total += 1
    return {"total": total, "largest": largest, **counts}


def report(name, r):
    def share(key):
        return f"{100 * r[key] / r['total']:.1f}%" if r["total"] else "-"

    print(f"{name}: {r['total']} changes; without --focus detail {share('without_detail')},"
          f" named {share('without_named')}; with it detail {share('detail')} ({r['detail']}),"
          f" named {share('named')} ({r['named']}); words detail {share('words_detail')} ({r['words_detail']}),"
          f" named {share('words_named')} ({r['words_named']}); largest {r['largest']} tokens", flush=True)


def run(angiogram, name, repo, changes, misses):
    with tempfile.TemporaryDirectory() as scratch:
        tree = str(pathlib.Path(scratch) / "tree")
        git(repo, "worktree", "add", "-q", "--no-checkout", "--detach", tree, changes[0][0])
        try:
            result = measure(angiogram, name, tree, changes, misses)
        finally:
            git(repo, "worktree", "remove", "--force", tree)
    report(name, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("angiogram")
    parser.add_argument("names", nargs="*", help="clones, or with --cases the projects to run (default: all)")
    parser.add_argument("--cases")
    parser.add_argument("--clones")
    parser.add_argument("--fetch-only", action="store_true")
    parser.add_argument("--misses", action="store_true")
    args = parser.parse_intermixed_args()
    if bool(args.cases) != bool(args.clones) or not (args.cases or args.names):
        sys.exit(__doc__)
    angiogram = str(pathlib.Path(args.angiogram).resolve())

    results = []
    if args.cases:
        projects = json.loads(pathlib.Path(args.cases).read_text(encoding="utf-8"))
        for name in args.names or projects:
            repo = fetch(args.clones, name, projects[name])
            if args.fetch_only:
                print(f"{name}: fetched", flush=True)
                continue
            changes = [(c["parent"], c["q"], set(c["files"])) for c in projects[name]["changes"]]
            results.append(run(angiogram, name, repo, changes, args.misses))
    else:
        for repo in args.names:
            changes = list(history(repo))
            if changes:
                results.append(run(angiogram, pathlib.Path(repo).resolve().name, repo, changes, args.misses))
    if len(results) > 1:
        total = {key: sum(r[key] for r in results) for key in results[0]}
        total["largest"] = max(r["largest"] for r in results)
        report("all", total)


if __name__ == "__main__":
    main()
