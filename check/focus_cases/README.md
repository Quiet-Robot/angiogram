# Changes used to measure `--focus`

Each change is a commit (`sha`), its parent, the task (`q`, from the subject) and the source files it edited. Make the outline from the parent, at 2,000 tokens, and see whether it lists one of the files. `check/focus.py` does this:

```sh
python3 check/focus.py ./angiogram --cases check/focus_cases/tuning.json --clones DIR
```

It prints two numbers apart: files shown in detail, and files shown in detail or only named by path. `--misses` lists the changes that are not shown in detail.

- `tuning.json`: looked at while changing the ranking. Its numbers are optimistic.
- `fresh.json`: was run once for the numbers in the README, with no tuning afterwards. Its changes are no longer unseen, so a later change to the ranking needs a new set to prove itself.
- `misses.md`: what `--focus` still misses.
