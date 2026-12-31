# Changes used to measure `--focus`

Each change is a commit (`sha`), its parent, the task (`q`, from the subject) and the source files it edited. Make the outline from the parent, at 2,000 tokens, and see whether it lists one of the files. `check/focus.py` does this from a clone's recent history.

- `tuning.json`: looked at while changing the ranking. Its numbers are optimistic.
- `fresh.json`: never run. Keep it for the final number, and don't tune on it.
- `misses.md`: what PR 11 misses on the public tuning projects.
