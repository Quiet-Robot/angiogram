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

`--focus` takes the task in plain words and lists the files closest to it first. Each file shows fewer definitions, so that more files fit, and those that match the task come first.

Colours show only in a terminal. Output sent to a file, a pipe or an agent is plain text. `--color always` or `never` and `NO_COLOR` override that.

## Give it to your agent

Any agent that can run commands can use it. Add this to the project's `AGENTS.md` or `CLAUDE.md`:

```markdown
Before exploring this codebase, run `angiogram . -t 2000 --focus "<your task>"` to see where to start.
To find where something is defined, search the output of `angiogram . --tags`.
```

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
- `--focus` scores each file by the task's words (BM25) in its text, path and definitions. A file that uses or is used by a close one moves up too, and tests and vendored code count half. Files that don't match keep their usual order behind the rest. No model or network is involved.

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

For 60 recent commits in each project, the map was made from the code before the commit, at 2,000 tokens, with the commit's subject as the task. The table shows how often the map listed at least one of the files the commit edited. These five projects were not used to tune the ranking.

| Repository | Without `--focus` | With it |
|---|---:|---:|
| Django | 0% | 95% |
| Gin | 70% | 100% |
| Requests | 83% | 87% |
| Tokio | 7% | 95% |
| Vue core | 10% | 93% |

A plain keyword count in the same short format reached 75% to 100% (86% on average, against 94% for `--focus`). A commit subject is written after the work, so it names things more exactly than a request often does. `check/focus.py` repeats the first two columns.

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

`blood test --all-reaching`. The scripts in `check/` list definitions with Python's `ast`, the TypeScript compiler and tree-sitter, to compare with `--tags`.

## Licence

[MIT](LICENSE)
