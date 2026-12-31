<img src="assets/header.svg" alt="angiogram: an outline of any codebase, for AI coding agents" width="100%">

[![written in Blood](assets/badge.svg)](https://github.com/anomalyco/blood)

Prints a short outline of any codebase for an AI coding agent: the most used files first, with their main functions, classes and types, and which files use which.

An angiogram is a picture of blood vessels. This one shows how the parts of a codebase connect.

**Experimental.** Written in [Blood](https://github.com/anomalyco/blood) 0.0.26. Blood is early pre-alpha and changes without backward compatibility, so a later version may not build this.

This is an independent project. It is not made, endorsed by or affiliated with Anomaly, the makers of Blood.

## Download

There is no release yet. The workflow `Downloads` builds an archive for each Linux below and keeps it for a while with its run, under Actions, for people signed in to GitHub. It holds the program, this file and the licenses. You need neither Blood nor Clang to use it.

| System | Needs | Tested |
|---|---|---|
| Linux x86-64 | glibc 2.34 or newer, any x86-64 processor | Yes, with glibc 2.34 and 2.36 |
| Linux arm64 | glibc 2.34 or newer | Only on an emulated processor, with glibc 2.34 and 2.36 |
| Windows x86-64 | Windows 10 or 11, and probably the Microsoft Visual C++ Redistributable | Not yet, and there is no archive. `python check/pack.py dist` builds, tests and packs one on Windows. Blood calls its Windows support experimental. |
| macOS on Apple Silicon | macOS 15 or newer | Not yet, and there is no archive. `python3 check/pack.py dist` builds, tests and packs one on a Mac. |

glibc 2.34 is in RHEL 9; Ubuntu 22.04 and Debian 12 have newer ones. Alpine Linux has no glibc, so the program does not run there.

To check a download, run `sha256sum -c` with the `.sha256` file beside the archive. `check/archive_test.py` tests an archive in a clean folder.

## Install

Needs Clang 16 or newer, and Linux (x86-64 or arm64) or macOS 15 on Apple Silicon. Only Linux x86-64 has been tested.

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
./angiogram path/to/project             # about 4,000 tokens
./angiogram path/to/project -t 1000     # smaller
./angiogram path/to/project --tags      # every definition as path:line:name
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

Colors show only in a terminal. Output sent to a file, a pipe or an agent is plain text. `--color always` or `never` and `NO_COLOR` override that.

## Tell your agent

Copy into `AGENTS.md` or `CLAUDE.md`, with `angiogram` on the agent's `PATH`:

```markdown
- At the start of work in a code base you don't know, run `angiogram .` for an outline.
- To find where a name is defined, run `angiogram . --tags | grep ':NAME$'` (prints `path:line:name`).
- The outline is a guess, not a parser's answer: check it in the files.
```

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
- Files are ranked with PageRank over those links.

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

## Speed

On 4 cores: Django 0.1 s, VS Code (16,181 files) 1.3 s, the Linux kernel (78,282 files) 6 s.

## What isn't tested

- Whether the map helps an agent finish a task or saves tokens.
- Whether the ranking puts the right files first. It has only been looked over.
- macOS and Windows. Linux arm64 has only been tested on an emulated processor.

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

`blood test --all-reaching`. The scripts in `check/` list definitions with Python's `ast`, the TypeScript compiler and tree-sitter, to compare with `--tags`.

## License

[MIT](LICENSE)
