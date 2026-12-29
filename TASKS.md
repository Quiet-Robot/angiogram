# Open tasks

Each task stands alone. A task is done when `blood check`, `blood lint` and `blood test --all-reaching` pass, a new test covers it, and `--tags` on the repositories in the README finds no fewer definitions than before.

## Accuracy

1. **Measure the unmeasured languages.** Add Dart, Elixir, Erlang, Haskell, Clojure, SQL, Terraform and Zig to `check/tree_sitter_defs.py`, one at a time. Compare each on one well-known public repository, fix what is missed and add the row to the README.
2. **Bring Scala to 99%.** Compare on Play Framework, group the missed definitions by cause and fix the largest groups.
3. **Bring C and C++ to 99%.** Same, on Redis and LevelDB. Most misses are around macros.
4. **JSX text with quotes.** An apostrophe in text such as `<p>Don't</p>` must not hide the definitions after it.

## Languages

5. **Own entries for Nim, Julia, Perl, R and Groovy.** They use the general rules now. Add an entry in `langs.blood`, a test and a check for each. Perl also needs its `=pod` to `=cut` documentation skipped.
6. **Files without an extension.** Read the `#!` line to pick the language.
7. **Operator methods.** List Ruby `==` and `[]`, C# operators and C++ `operator` functions by name.

## Ranking

8. **C headers.** When a file includes `linux/string.h`, prefer the file at that path over other files named `string`. Done when `arch/csky/lib/string.c` is no longer near the top for the Linux kernel.
9. **Re-exported names.** Follow `export * from` in TypeScript and imports in Python's `__init__.py` to the file that defines the name.

## Platforms

10. **macOS and Linux arm64.** Build, run the tests and compare the output with Linux x86-64.
