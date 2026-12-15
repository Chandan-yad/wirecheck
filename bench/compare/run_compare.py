"""Run wirecheck, pyright, mypy and ruff on the same agent-style defects and print a table.

    pip install pyright mypy ruff
    python bench/compare/run_compare.py            # markdown table on stdout
    python bench/compare/run_compare.py --json out.json

Each tool runs with the settings a project would most likely have turned on:
pyright `basic` (its default), mypy with `--check-untyped-defs` (otherwise mypy skips
unannotated functions entirely, which would be unfair to it), ruff with its correctness rules (`F`, pyflakes; style rules would
only add noise). wirecheck counts errors and warnings, not info.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import BASE, CASES, CLEAN  # noqa: E402

TOOLS = ("wirecheck", "pyright", "mypy", "ruff")
ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "b",
    "GIT_AUTHOR_EMAIL": "b@b",
    "GIT_COMMITTER_NAME": "b",
    "GIT_COMMITTER_EMAIL": "b@b",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=ENV)


def write(root: Path, files: dict[str, str]):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def build(root: Path, change: dict[str, str]):
    sh(["git", "init", "-q", "-b", "main"], root)
    write(root, BASE)
    sh(["git", "add", "-A"], root)
    sh(["git", "commit", "-qm", "base"], root)
    for rel in [r for r, t in change.items() if t is None]:
        (root / rel).unlink()
    write(root, {r: t for r, t in change.items() if t is not None})
    # a deleted test is expressed by rewriting the file without it; nothing else to do


def diags_wirecheck(root: Path):
    out = sh([sys.executable, "-m", "wirecheck", "check", "--format", "json", "--no-cache", "--fail-on", "never"], root)
    data = json.loads(out.stdout or "{}")
    return [(f["path"], f["line"]) for f in data.get("findings", []) if f["severity"] in ("error", "warning")]


def diags_pyright(root: Path):
    (root / "pyrightconfig.json").write_text('{"include": ["shop", "tests"]}')
    out = sh(["pyright", "--outputjson"], root)
    data = json.loads(out.stdout or "{}")
    res = []
    for d in data.get("generalDiagnostics", []):
        if d.get("severity") in ("error", "warning"):
            res.append((os.path.relpath(d["file"], root), d["range"]["start"]["line"] + 1))
    return res


def diags_mypy(root: Path):
    out = sh(
        [
            sys.executable,
            "-m",
            "mypy",
            "--check-untyped-defs",
            "--no-error-summary",
            "--no-incremental",
            "--cache-dir",
            os.devnull,
            "shop",
            "tests",
        ],
        root,
    )
    res = []
    for line in out.stdout.splitlines():
        m = re.match(r"(.+?):(\d+): (error|warning)", line)
        if m:
            res.append((m.group(1), int(m.group(2))))
    return res


def diags_ruff(root: Path):
    out = sh(["ruff", "check", "--select", "F", "--output-format", "json", "--no-cache", "shop", "tests"], root)
    return [(os.path.relpath(d["filename"], root), d["location"]["row"]) for d in json.loads(out.stdout or "[]")]


RUNNERS = {"wirecheck": diags_wirecheck, "pyright": diags_pyright, "mypy": diags_mypy, "ruff": diags_ruff}


def run_case(case):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        build(root, case["change"])
        return {t: RUNNERS[t](root) for t in TOOLS}


def caught(diags, expect):
    path, line = expect
    lines = line if isinstance(line, tuple) else (line,)
    return any(p == path and (line is None or ln in lines) for p, ln in diags)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args()

    rows, clean_rows = [], []
    for case in CASES:
        d = run_case(case)
        rows.append({"id": case["id"], "family": case["family"], **{t: caught(d[t], case["expect"]) for t in TOOLS}})
    for case in CLEAN:
        d = run_case(case)
        changed = set(case["change"])
        clean_rows.append({"id": case["id"], **{t: sum(p in changed for p, _ in d[t]) for t in TOOLS}})

    mark = {True: "✅", False: "—"}
    print("| defect | family | " + " | ".join(TOOLS) + " |")
    print("| --- | --- | " + " | ".join("---" for _ in TOOLS) + " |")
    for r in rows:
        print(f"| {r['id']} | {r['family']} | " + " | ".join(mark[r[t]] for t in TOOLS) + " |")
    print("| **caught** | | " + " | ".join(f"**{sum(r[t] for r in rows)}/{len(rows)}**" for t in TOOLS) + " |")
    print()
    print("| correct dynamic code | " + " | ".join(TOOLS) + " |")
    print("| --- | " + " | ".join("---" for _ in TOOLS) + " |")
    for r in clean_rows:
        print(f"| {r['id']} | " + " | ".join(str(r[t]) for t in TOOLS) + " |")
    print("| **false alarms** | " + " | ".join(f"**{sum(r[t] for r in clean_rows)}**" for t in TOOLS) + " |")
    if args.json:
        Path(args.json).write_text(json.dumps({"defects": rows, "clean": clean_rows}, indent=2))


if __name__ == "__main__":
    main()
