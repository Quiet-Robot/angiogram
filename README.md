<img src="assets/header.svg" alt="angiogram: an outline of any codebase, for AI coding agents" width="100%">

[![written in Blood](assets/badge.svg)](https://github.com/anomalyco/blood)

Prints a short outline of any codebase for an AI coding agent: the most used files first, with their main functions, classes and types, and which files use which.

An angiogram is a picture of blood vessels. This one shows how the parts of a codebase connect.

**Experimental.** Written in [Blood](https://github.com/anomalyco/blood) 0.0.26. Blood is early pre-alpha and changes without backward compatibility, so a later version may not build this.

This is an independent project. It is not made, endorsed by or affiliated with Anomaly, the makers of Blood.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/Quiet-Robot/angiogram/main/install.sh | sh
```

This puts the latest release in `~/.local/bin`, after checking its checksum. There are binaries for Linux (x86-64 and arm64, glibc 2.34 or newer, such as Ubuntu 22.04) and macOS on Apple Silicon. You can also download them from [Releases](https://github.com/Quiet-Robot/angiogram/releases).

On a Mac, prefer the command above. The macOS binary isn't signed with an Apple developer certificate, and a browser marks what it downloads, so macOS may refuse to open a copy from the Releases page. We haven't tested that way. If you trust the file, and its checksum matches the one in the release, `xattr -d com.apple.quarantine` followed by the path of the `angiogram` file removes the mark. Or build it yourself, as below.

### Build from source

Needs Clang 16 or newer.

```sh
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.26
export PATH="$HOME/.blood/bin:$PATH"

git clone https://github.com/Quiet-Robot/angiogram
cd angiogram
blood build -o angiogram
```

The build downloads two packages from Blood's own repository, `walk` and the `git.config` it depends on, at the versions fixed in `package.lock`. With another version of Blood installed, `blood` offers to download 0.0.26.

## Use

```sh
angiogram path/to/project             # about 4,000 tokens
angiogram path/to/project -t 1000     # smaller
angiogram path/to/project --focus "password reset emails arrive twice"
angiogram path/to/project --tags      # every definition as path:line:name
```

```
# 2 of 710 source files, most used first. Numbers are lines.
# Approximate, by files: other (9).
caddy.go (used by 204)
  uses: admin.go, context.go, modules.go, logging.go, storage.go, +6 more
  68: type Config struct
  98: type App interface
  104: func Run(cfg *Config) error
```

`--focus` takes the task in plain words and lists the files closest to it first. Each file shows fewer definitions, so that more files fit, and those that match the task come first. A file without definitions is listed too when the task's words are in it or its path. About a quarter of the tokens names the next files by path only, under `# More files, by path only:`. These are just next in the order, and some may not match the task at all. The whole output stays within `-t`, header included; only a limit smaller than the header itself gives the header alone. A folder without any definition is listed as without `--focus`. A task made only of common words such as "fix the" changes nothing. It works with `--json` too, but not with `--tags` or `--tests`.

`angiogram` on its own in a terminal shows an intro screen; `--intro` shows it anywhere. To a pipe or an agent, `angiogram` on its own still prints the map of the current folder.

Colors show only in a terminal. Output sent to a file, a pipe or an agent is plain text. `--color always` or `never` and `NO_COLOR` override that.

## Tests a change affects

```sh
git diff --name-only --no-renames main | ./angiogram --tests     # changed files from standard input
./angiogram path/to/project --tests src/a.py src/b.py            # or as arguments, after the folder
```

```
0	tests/test_b.py
1	tests/test_a.py
2	tests/test_web.py
```

Each line is a distance, a tab and a test file, the closest first. 0 is a changed test itself, 1 uses a changed file directly, 2 uses it through one other file. Paths are relative to the folder you give; from a subfolder, use `git diff --relative`. Without `--no-renames`, git leaves out the old name of a renamed file.

| Exit code | Meaning |
|---|---|
| 0 | Every changed file could be followed to a test, and no other file was found that may use one of them. |
| 1 or 2 | The folder can't be read, or the command line is wrong. |
| 3 | It can't tell for at least one file. **Run all tests.** |

With 3, the list is still printed, and standard error names each file under "Can't tell for" with the reason: a deleted file, a configuration or lock file, documentation, a language whose links can't be relied on, a file that no test was found for, a configuration file such as `conftest.py` that uses a changed file, or a file, test or not, that may use a changed or affected file in a way that no link shows. Examples are `import app` for a function that `app` takes from another file, a variable in a settings file, and a Java class that a test of the same package uses without importing it.

A shared name is enough for that. Definitions come in more forms than angiogram recognizes, so it doesn't rely on having found them all: every name in a changed or affected file counts, unless that file imports it or it is a reserved word such as `if` or `int`. When another file says one of these names and no link shows where it gets it, that may be a use: `"a".Shout()` doesn't say which file `Shout` is in. Macros, names in strings and names in other languages count too. So does a string that spells the module or path of such a file, as in `importlib.import_module("lib.tools")`.

Two kinds of names in that other file don't count, unless they stand after a dot, where they can belong to anything: a name that the file defines itself, and one that it clearly gets from another file. In Python and TypeScript that takes an import of that very name; in Go, Java, Kotlin and Scala a definition in the same folder is enough. In other languages only the file's own names are clear. Names in strings and in other languages count too.

No changed files at all also gives 3, because a failed `git diff` looks the same.

```sh
if tests=$(git diff --name-only --no-renames main | ./angiogram --tests); then
  echo "$tests" | cut -f2     # run these
else
  echo "run all tests"
fi
```

`check/affected_tests.py` measures this on the newest 20 commits that changed code and tests together. It gives angiogram only the other changed files and counts how many of the changed tests are listed.

| Repository | Up to commit | Changed tests listed | Commits with all listed | Share of all tests listed (median) | Commits with exit 3 | Missed a test with exit 0 |
|---|---|---:|---:|---:|---:|---:|
| Flask | `49943b5a` | 34 of 35 (97%) | 19 of 20 | 67% | 20 | 0 |
| Zod | `43ef1883` | 25 of 39 (64%) | 9 of 20 | 35% | 20 | 0 |
| Caddy | `623189a0` | 27 of 27 (100%) | 20 of 20 | 91% | 20 | 0 |

So for all 60 commits it said to run all tests, and the list is only a guide to which ones to run first. Zod's tests import the whole package, `import * as z from "zod/v4"`, and names re-exported that way are not linked. A first version did not report tests without links and missed tests with exit 0 in 9 of the 20 Zod commits. The rules for missing links were added because of that and of small examples. On the 40 such commits before these, which no rule was based on, 92% (Flask), 44% (Zod) and 93% (Caddy) of the changed tests were listed. None was missed with exit 0, but only because all 120 ended with 3.

This is careful on purpose, and common names such as `get` or `run` make it say 3 nearly always. Given one source file at a time, it ended with 0 for none of the 14 files with definitions in this repository, the 67 in Flask, the 265 in Zod and 151 of those in Caddy (every second one). Before shared names counted, that was 9, 33, 0 and 27, but the same rules gave a wrong 0 in small examples. Expect 0 only in small projects.

What it can't see:

- Names that are made at run time, by macros or by a language form that angiogram doesn't read. They are not noticed, so 0 means "nothing else was found" and is not a proof. Before a release, the full test run stays the safe choice.
- Tests that start the program from outside, or reach it over a network.
- Files it doesn't read: hidden, ignored, binary or over 1 MB, without an extension, and data files that the code loads.
- Another definition with the same name. A file that defines or imports `load` and also uses a `load` from elsewhere, without a dot, seems to use only its own.

Every file in a test folder counts as a test, helpers too.

## JSON and MCP

```sh
./angiogram path/to/project --json                 # the outline; -t counts the JSON
./angiogram path/to/project --json --tags          # every definition
./angiogram path/to/project --json --tests a.py    # the affected tests
```

```json
{"version":1,"kind":"tests","total":1,"items":[{"distance":1,"path":"tests/test_a.py"}],"more":0,"complete":true,"no_changes":false,"unsure":[],"unsure_more":0,"outside":[]}
```

Each document is one line, in the order of the text. `version` changes when the shape does, `total` counts all items and `more` those left out. As in the text, `-t` only limits the outline.

| `kind` | Each item | Other fields |
|---|---|---|
| `outline` | `path`, `used_by`, `uses`, `uses_more`, `definitions` (`line`, `depth`, `name`, `signature`), `definitions_more` | `source_files`, `approximate` (`language`, `files`); with a task also `also` (the next files, paths only) and `also_more` (those left out of it) |
| `files`, for a folder without definitions | `path` | |
| `tags` | `path`, `line`, `name` | |
| `tests` | `distance`, `path` | `complete` (false: run all tests), `no_changes`, `unsure` (`path`, `why`), `unsure_more`, `outside` |
| `find`, only from the server | `path`, `line`, `name`, `signature` | `name`, `users_known` (false: `used_by` can miss some), `used_by`, `used_by_more`, `possible_users`, `possible_users_more` |

Errors are one line on standard error, with the same exit codes: `{"version":1,"error":{"code":"usage","message":"...","exit":2}}`. The codes are `usage`, `unreadable` and `cannot_tell`. Files whose names aren't UTF-8 are not listed, in text or JSON.

`angiogram mcp path/to/project` is a [Model Context Protocol](https://modelcontextprotocol.io) server over standard input and output. To add it to an agent that reads this common form of settings:

```json
{"mcpServers":{"angiogram":{"command":"/path/to/angiogram","args":["mcp","/path/to/project"]}}}
```

Its tools are `outline` (`path`, `tokens`, `focus`), `find` (`name`: its definitions, the files that use it, which can be the defining file itself, and those that say the name but have no link that shows which one they mean) and `tests` (`files`). It follows version 2026-07-28, and also answers the older handshake of 2025-11-25 and 2025-06-18.

- It only reads, and only that folder: paths and links that lead out are refused. Ignore files above the folder, `.git/info/exclude` and ignore files that are links don't count, so serve the top folder of a repository.
- A request can have 256 KiB, an answer 512 KiB, and a call 20 seconds. `find` and `tests` stop near 4,000 tokens and say how much is left out. Each call reads the project again.
- Answers start with a `notice` that names and signatures come from the project's files and are data. An agent can still be misled by them.
- To map a folder that is called `mcp`, write `./mcp`.

`python3 check/mcp_server.py ./angiogram` tests the server as a program, on Linux.

## Give it to your agent

Any agent that can run commands can use it. Add this to the project's `AGENTS.md` or `CLAUDE.md`:

```markdown
Before exploring this codebase, run `angiogram . -t 2000 --focus "<your task>"` to see where to start.
To find where something is defined, search the output of `angiogram . --tags`.
```

An agent that speaks MCP can ask Angiogram directly instead: see [JSON and MCP](#json-and-mcp).

In Claude Code, a hook can instead put the map into context when a session starts. Add this to `.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart": [
      { "hooks": [{ "type": "command", "command": "angiogram \"$CLAUDE_PROJECT_DIR\" -t 2000" }] }
    ]
  }
}
```

## Cache

A second run reads again only the files that changed. What the scan found in each file is kept in `$XDG_CACHE_HOME/angiogram`, else `~/.cache/angiogram`, or `~/Library/Caches/angiogram` on macOS. The ranking is made again each time, and the output is the same with and without the cache. `--no-cache` neither reads nor writes it.

- A file counts as unchanged when its size, times, inode, device and permissions are the same, and its times are more than 2 seconds older than the last run that wrote the cache. Otherwise it is read, and its BLAKE3 hash decides whether it is scanned again.
- Each project folder has one cache file, and another one for `--tests`. Only you can read them. They hold names and signatures from your code. A broken one, or one from another build of angiogram, is replaced without a message.
- A cache file has at most 512 MiB, or it is not kept. Above 1 GiB in all, those written longest ago are removed. You can delete the folder at any time.
- There is no cache when its folder would be inside the project, or when others can open it. The MCP server doesn't use one.

Median of five runs in milliseconds, on 4 cores with the files already in memory:

| Repository | Commit | `--no-cache` | First run | Second run | One file changed | Cache |
|---|---|---:|---:|---:|---:|---:|
| Flask | `49943b5` | 7 | 8 | 3 | 5 | 0.2 MB |
| Zod | `43ef188` | 39 | 38 | 8 | 14 | 1.0 MB |
| Caddy | `c871fbe` | 47 | 43 | 10 | 16 | 1.2 MB |
| VS Code | `2b340e8` | 1,152 | 1,291 | 416 | 509 | 55.4 MB |
| Linux | `f69035c` | 6,892 | 8,124 | 2,010 | 2,520 | 226.9 MB |

Times vary by 20% or more between measurements. The first run on a large project is slower, as it also writes the cache, and on Linux it took 0.8 GB of memory instead of 0.5 GB. Any change writes the whole cache file again.

`--tests` keeps more about each file, so it needs more time and memory. Measured once, on 4 cores with 8 GB, for a file that many others use:

| Repository | Changed file | `--no-cache` | Second run | Most memory, without and with the cache |
|---|---|---:|---:|---:|
| VS Code | `src/vs/base/common/event.ts` | 5.7 s | 1.6 s | 0.4 GB, 0.6 GB |
| Linux | `include/linux/list.h` | 116 s | 118 s | 3.3 GB, 4.1 GB |

On Linux this cache would be 710 MB. That is above the limit, so it is not kept and a second run is no faster: use `--no-cache` there, which takes less memory.

A disk that reports false times can hide a change, and so can a clock that was set back or a program that writes to a file through a memory mapping. Use `--no-cache` there. The cache is not tested on macOS or network disks.

`python3 check/cache.py ./angiogram REPO...` compares the output with and without the cache after edits, deletions, renames and branch switches, on a copy of each repository. With `--time` it measures.

## Languages

**Precise** means it finds at least 99% of the definitions a real parser finds. The output names the languages in a project that are only approximate.

| Level | Languages |
|---|---|
| Precise | Python, TypeScript, JavaScript, Go, Rust, Java, C#, Ruby, PHP, Kotlin, Swift |
| Approximate, measured | C, C++, Scala, Lua, Shell |
| Approximate, only looked over | Dart, Elixir, Erlang, Haskell, Lisp and Clojure, SQL, Terraform, Zig, Blood |
| General rules, only looked over | Any other text file with an extension. Tried on Nim, Julia and Perl. |

Scripts inside Vue and Svelte files are read as TypeScript. A project with no definitions gets a list of its files instead.

## How it works

- Follows `.gitignore` and skips hidden folders, binary files and files over 1 MB.
- A small tokenizer finds definitions. It is not a full parser.
- File A uses file B when A mentions a name B defines and also imports that name, B's module or B's folder. Languages that see their own folder without importing it, such as Go and Java, link there too.
- Files are ranked with PageRank over those links. Tests and vendored code (`third_party`, `vendor`, `upstream`) are listed after everything else.
- `--focus` scores each file by the task's words (BM25) in its text, path and definitions. A file that uses or is used by a close one moves up too, and tests and vendored code count half. A file without definitions is ranked the same way. Files that don't match keep their usual order behind the rest. No model or network is involved.

## Accuracy

Checked with Blood 0.0.26 on Linux x86-64, at the December 29, 2026 versions of these repositories. "Found" is the share of the parser's definitions that angiogram lists. "Agreed" is the share of angiogram's definitions that the parser lists too.

| Repository | Definitions | Found | Agreed |
|---|---:|---:|---:|
| Flask (Python) | 927 | 100% | |
| Django (Python) | 39,547 | 100% | |
| Zod (TypeScript) | 3,464 | 99.9% | |
| VS Code (TypeScript) | 204,374 | 99.9% | |
| Caddy (Go) | 4,669 | 100% | 100% |
| Tokio (Rust) | 9,850 | 100% | 90.0% ¹ |
| Guava (Java) | 64,087 | 99.0% | 99.9% |
| Newtonsoft.Json (C#) | 9,350 | 100% | 99.2% |
| Rails (Ruby) | 54,966 | 99.3% | 99.9% |
| Laravel (PHP) | 38,304 | 100% | 100% |
| OkHttp (Kotlin) | 7,796 | 100% | 98.3% |
| Alamofire (Swift) | 2,763 | 99.7% | 100% |
| Redis (C) | 11,581 | 97.8% | 93.0% ¹ |
| LevelDB (C++) | 2,170 | 98.4% | 90.6% ¹ |
| Play Framework (Scala) | 8,397 | 97.1% | 92.6% |
| telescope.nvim (Lua) | 569 | 98.6% | 99.5% |
| Oh My Zsh (Shell) | 870 | 97.0% | 68.3% ¹ |

¹ In a sample, the extra definitions were real ones that the parser missed, for example inside macros or in zsh syntax.

Python was compared with `ast`, TypeScript with the TypeScript 5 compiler and the rest with tree-sitter. Definitions inside functions and anonymous classes are left out for the tree-sitter languages.

## How well `--focus` works

For 60 changes in each project, the map was made from the code before the change, at 2,000 tokens, with the change's subject as the task. A change counts when the map lists at least one of the files it edited. There are two numbers, and they mean different things:

- **In detail**: an edited file is shown with at least one of its definitions.
- **Or by path**: it is shown in detail, or only named by its path.

"Word count" is a simpler method for comparison: the same map and size, with the files ordered by how often they say the task's words.

| Changes | `--focus`, in detail | `--focus`, or by path | Word count, in detail | Word count, or by path | Without `--focus`, or by path |
|---|---:|---:|---:|---:|---:|
| 480 used to tune, 8 projects | 94.8% | 99.6% | 75.2% | 95.8% | 37.7% |
| 720 fresh, 12 projects | **89.4%** | **98.5%** | 69.6% | 92.1% | 28.5% |

The 99% holds only for the changes the ranking was tuned on. The fresh ones were run once, after the code was final:

| Project | `--focus`, in detail | `--focus`, or by path | Word count, in detail | Word count, or by path | Without `--focus`, or by path |
|---|---:|---:|---:|---:|---:|
| Express | 100% | 100% | 100% | 100% | 100% |
| FastAPI | 86.7% | 96.7% | 93.3% | 96.7% | 30.0% |
| Laravel framework | 81.7% | 95.0% | 43.3% | 75.0% | 3.3% |
| OkHttp | 78.3% | 96.7% | 58.3% | 85.0% | 0% |
| Svelte | 90.0% | 98.3% | 56.7% | 91.7% | 6.7% |
| Axum | 93.3% | 100% | 91.7% | 100% | 15.0% |
| Cobra | 100% | 100% | 98.3% | 100% | 76.7% |
| Click | 100% | 100% | 96.7% | 100% | 68.3% |
| Prometheus | 95.0% | 100% | 46.7% | 93.3% | 1.7% |
| Rails | 85.0% | 98.3% | 28.3% | 73.3% | 3.3% |
| Vite | 78.3% | 96.7% | 66.7% | 91.7% | 11.7% |
| pytest | 85.0% | 100% | 55.0% | 98.3% | 25.0% |

- A change's subject is written after the work, so it names things more exactly than a request often does. **Real requests will likely do worse.**
- A path is only a hint. Much of the gain in the second number comes from naming many files: the word count reaches 92% that way too.
- On the tuning changes, the version before the path list reached 94.4% in detail and 94.8% by either. Naming paths raised the second number, not the first.

To repeat the numbers, which downloads the projects into a folder outside this one:

```sh
python3 check/focus.py ./angiogram --cases check/focus_cases/tuning.json --clones ../focus-clones
python3 check/focus.py ./angiogram --cases check/focus_cases/fresh.json --clones ../focus-clones
```

## Speed

On 4 cores: Django 0.1 s, VS Code (16,181 files) 1.3 s, the Linux kernel (78,282 files) 6 s.

## What isn't tested

- Whether the map helps an agent finish a task or saves tokens.
- Whether the ranking without `--focus` puts the right files first. It has only been looked over.
- `--focus` with a vague task, or one in a language other than the code's. It matches words, not meaning.
- Windows. Linux (x86-64 and arm64) and macOS on Apple Silicon are built and tested on every change, and find the same definitions in this repository.

## Known limits

- C links go by name, so a common function defined in many places can lift the wrong file. In the Linux kernel, one processor's `string.c` ranks second.
- Text with quotes inside JSX can hide the definitions after it.
- Names re-exported under another module can be linked to the wrong file or not at all.
- Operator methods, such as Ruby's `==`, and Python module variables are not listed.
- Files without an extension are not read, even with a `#!` line.
- Token counts are estimates (bytes / 4).

## Adding a language

Most languages are one entry in `langs.blood`: extensions, comment and string styles, and the words that start a definition. `TASKS.md` lists what is still missing.

## Tests

`blood test --all-reaching`. The scripts in `check/` list definitions with Python's `ast`, the TypeScript compiler and tree-sitter, to compare with `--tags`. `check/affected_tests.py` measures `--tests` on real commits.

## License

[MIT](LICENSE). The built program also contains code from Blood: see [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES).
