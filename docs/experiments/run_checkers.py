"""Run location-sensitive static fixtures against all six experiment checkers.

Expected errors are marked with ``# expect-error`` on the offending line.
No error suppression is used. Exit 1 means a required checker disagrees;
optional checker disagreements are reported separately.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TOOLS = HERE / ".tools" / "bin"
REQUIRED = ("mypy", "pyright")
OPTIONAL = ("ty", "basedpyright", "pyrefly", "zuban")
VERSIONS = {
    "mypy": "2.4.1",
    "pyright": "1.1.414",
    "ty": "1.5.0",
    "basedpyright": "1.40.2",
    "pyrefly": "1.5.3",
    "zuban": "0.11.2",
}


def diagnostics(tool: str, text: str, case: Path) -> set[int]:
    """Extract primary error locations, excluding notes and imported errors."""
    found: set[int] = set()
    lines = text.splitlines()
    # Require a real path boundary before the basename: a case named
    # ``definition.py`` must not inherit diagnostics from
    # ``negative_definition.py``. The lookbehind rejects filename characters
    # while allowing a leading ``/`` or start of line.
    escaped = rf"(?<![A-Za-z0-9_.-]){re.escape(case.name)}"
    for index, line in enumerate(lines):
        patterns = (
            rf"^(?:.*/)?{escaped}:(\d+):(?:\d+:)? error:",
            rf"^\s*(?:.*/)?{escaped}:(\d+):\d+ - error:",
            rf"^\s*ERROR .*{escaped}:(\d+):\d+",
        )
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                found.add(int(match.group(1)))
                break
        error_header = (
            re.match(r"^error(?:\[.*\])?:", line)
            if tool == "ty"
            else re.match(r"^\s*ERROR(?:\s|`)", line)
            if tool == "pyrefly"
            else None
        )
        if error_header:
            for following in lines[index + 1 : index + 5]:
                match = re.search(rf"{escaped}:(\d+):\d+", following)
                if match:
                    found.add(int(match.group(1)))
                    break
    return found


def command(tool: str, cases: list[Path]) -> list[str]:
    common = [str(path) for path in cases]
    if tool in {"mypy", "zuban"}:
        executable = "mypy" if tool == "mypy" else "zuban"
        extra = ["check"] if tool == "zuban" else []
        specific = (
            ["--no-color-output", "--cache-dir", str(HERE / ".cache" / tool)]
            if tool == "mypy" else []
        )
        return [
            str(TOOLS / executable), *extra, "--config-file", "/dev/null",
            "--python-version", "3.14", "--strict", "--no-error-summary",
            "--show-error-codes", *specific, *common,
        ]
    if tool in {"pyright", "basedpyright"}:
        return [
            str(TOOLS / tool), "--project", str(HERE / "pyrightconfig.json"),
            "--pythonversion", "3.14",
            "--pythonpath", str(TOOLS / "python"), "--level", "error", *common,
        ]
    if tool == "ty":
        return [
            str(TOOLS / tool), "check", "--python-version", "3.14",
            "--python", str(ROOT / ".venv"), "--no-progress", *common,
        ]
    return [
        str(TOOLS / tool), "check", "--python-version", "3.14",
        "--python-interpreter-path", str(ROOT / ".venv/bin/python"),
        "--summary=none", *common,
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="+", type=Path)
    parser.add_argument("--tool", choices=[*REQUIRED, *OPTIONAL])
    parser.add_argument("--json", type=Path, help="Write complete results here")
    args = parser.parse_args()
    cases = [path.resolve() for path in args.cases]
    env = os.environ.copy()
    # Preserve caller-supplied paths (the documented task directory) while
    # always making the workspace libraries and fixture parents importable.
    inherited = [
        entry for entry in env.get("PYTHONPATH", "").split(os.pathsep) if entry
    ]
    candidates = [
        *(str(Path(entry).resolve()) for entry in inherited),
        str(ROOT / "circuit/src"),
        str(ROOT / "dimensional/src"),
        *(str(p.parent) for p in cases),
    ]
    env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(candidates))
    # mypy uses MYPYPATH (not PYTHONPATH) to locate local source modules.
    env["MYPYPATH"] = env["PYTHONPATH"]
    results = []
    failed = False
    for tool in [args.tool] if args.tool else [*REQUIRED, *OPTIONAL]:
        completed = subprocess.run(
            command(tool, cases), cwd=ROOT, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        )
        actual: dict[str, list[int]] = {}
        expected: dict[str, list[int]] = {}
        for case in cases:
            actual[str(case)] = sorted(diagnostics(tool, completed.stdout, case))
            expected[str(case)] = [
                number for number, line in enumerate(case.read_text().splitlines(), 1)
                if "# expect-error" in line
            ]
        passed = actual == expected
        if not passed and tool in REQUIRED:
            failed = True
        record = {
            "tool": tool, "version": VERSIONS[tool], "required": tool in REQUIRED,
            "passed": passed, "expected": expected, "actual": actual,
            "command": command(tool, cases), "output": completed.stdout,
            "exit_code": completed.returncode,
        }
        results.append(record)
        print(f"{tool} {VERSIONS[tool]}: {'PASS' if passed else 'MISMATCH'}")
        if not passed:
            print(completed.stdout)
            print(json.dumps({"expected": expected, "actual": actual}, indent=2))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(results, indent=2) + "\n")
    return failed


if __name__ == "__main__":
    sys.exit(main())
