# blood-map

Prints a short outline of a Python, TypeScript or JavaScript codebase for an AI coding agent: the most used files first, with their main functions, classes and types, and which files use which.

**Experimental.** Written in [Blood](https://github.com/anomalyco/blood) 0.0.26. Blood is early pre-alpha and changes without backward compatibility, so a later version may not build this.

```sh
blood build -o blood-map
./blood-map path/to/project             # about 4,000 tokens
./blood-map path/to/project -t 1000     # smaller
./blood-map path/to/project --tags      # every definition as path:line:name
```

Building needs Blood 0.0.26 and Clang 16 or newer.

## How it works

- Follows `.gitignore` and skips hidden folders and files over 1 MB.
- A small tokenizer finds definitions. It is not a full parser.
- File A uses file B when A mentions a name B defines and also imports that name or B's module.
- Files are ranked with PageRank over those links.

## What works

Checked with Blood 0.0.26 on Linux x86-64 with 4 cores, at the December 29, 2026 versions of these repositories.

| Repository | Source files | Definitions in the language's own parser | Missed | Time |
|---|---:|---:|---:|---:|
| Flask (Python) | 83 | 927 | 0 | 6 ms |
| Django (Python) | 3,049 | 39,547 | 0 | 0.1 s |
| Zod (TypeScript) | 529 | 3,464 | 2 | 0.03 s |
| VS Code (TypeScript) | 16,181 | 204,374 | 243 | 1.2 s |

Python was compared with `ast`, and TypeScript and JavaScript with the TypeScript 5 compiler. Hidden folders are left out of the last two counts.

## What isn't tested

- Whether the map helps an agent finish a task or saves tokens.
- Whether the ranking puts the right files first. It has only been looked over.
- macOS, Linux arm64 and Windows.

## Known limits

- Text with quotes inside JSX can hide the definitions after it.
- Names re-exported under another module can be linked to the wrong file or not at all.
- Token counts are estimates (bytes / 4).
- Python module variables are not listed.

## Tests

`blood test --all-reaching`. The scripts in `check/` list definitions with Python's `ast` and the TypeScript compiler, to compare with `--tags`.
