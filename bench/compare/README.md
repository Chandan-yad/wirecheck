# wirecheck vs pyright, mypy and ruff

```bash
pip install -e . pyright mypy ruff
python bench/compare/run_compare.py --json bench/compare/results.json
```

[`cases.py`](cases.py) holds 15 agent-style defects on one small project, each made as a
change on top of a committed baseline, and 5 pieces of correct code that lean on dynamic
Python (`hasattr` guards, module `__getattr__`, `**kwargs` forwarding, `setattr`, a
registered plugin). A tool catches a defect when it reports anything on the defect's line;
any report on a changed file in a correct case is a false alarm.

Settings: pyright `basic` (its default); mypy `--check-untyped-defs` (without it mypy skips
unannotated functions, which would be unfair to it); ruff `--select F` (pyflakes, the
correctness rules); wirecheck errors and warnings.

Last run (pyright 1.1.414, mypy 2.3.1, ruff 0.16.9): [results.md](results.md).

What it shows, and what it does not:

* On names that do not exist and calls that do not fit, pyright and mypy already catch
  what wirecheck catches. If you run a type checker in CI, that half is not new.
* Missed registrations, unwired modules, gutted functions, test special-casing and
  weakened tests are not type errors; no other tool here reports them.
* The cases were written by wirecheck's author. The first run found one wirecheck false
  alarm (a registered plugin's `handle` reported as unused); it is fixed, with tests,
  and the table is from the run after the fix. The one miss (a one-line copied helper) is
  left as is, on purpose.
