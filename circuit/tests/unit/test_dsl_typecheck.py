"""Check the public DSL statically, using the workspace's locked checker versions.

Positive fixture files and the entire package are checked together. Negative
files run separately and every expected error must match both its location and
a diagnostic category. Imported-module errors, unexpected diagnostics, crashes,
unparseable output and missing diagnostics are failures.
"""

import json
import os
import re
import subprocess
import sys
import tomllib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2]
WORKSPACE = PACKAGE.parent
FIXTURES = PACKAGE / "tests" / "typing"
REFERENCE = PACKAGE / "tests" / "unit" / "reference_circuits.py"
SOURCES = PACKAGE / "src" / "circuit"
MARKER = re.compile(r"# E\[([a-zA-Z\-_|]+);([a-zA-Z\-_|]+)\]\s*$")
Location = tuple[Path, int]

# Pyright can emit an unknown-type follow-up on the same expression after
# encountering its primary error. Such a follow-up never satisfies a marker.
PYRIGHT_FOLLOWUPS = {
    "reportUnknownArgumentType",
    "reportUnknownMemberType",
    "reportUnknownVariableType",
}


@dataclass(frozen=True)
class Diagnostic:
    path: Path
    line: int
    code: str
    message: str

    @property
    def location(self) -> Location:
        return self.path, self.line


def locked_version(checker: str) -> str:
    with (WORKSPACE / "uv.lock").open("rb") as lock:
        packages = tomllib.load(lock)["package"]
    return next(package["version"] for package in packages if package["name"] == checker)


def check_version(checker: str) -> None:
    process = subprocess.run(
        [sys.executable, "-m", checker, "--version"],
        cwd=WORKSPACE,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert process.returncode == 0, process.stdout + process.stderr
    actual = process.stdout.strip()
    expected = locked_version(checker)
    assert actual.startswith(f"{checker} {expected}") and (
        actual == f"{checker} {expected}" or actual[len(checker) + len(expected) + 1] == " "
    ), f"Expected the locked {checker} {expected}, got {actual}"


def expected_locations(paths: list[Path], checker: str) -> dict[Location, set[str]]:
    result: dict[Location, set[str]] = {}
    for path in paths:
        for line_number, line in enumerate(path.read_text().splitlines(), 1):
            if "# E[" not in line:
                continue
            match = MARKER.search(line)
            assert match, f"Malformed diagnostic marker: {path}:{line_number}"
            codes = match.group(1 if checker == "mypy" else 2).split("|")
            result[path.resolve(), line_number] = set(codes)
    return result


def run_checker(
    checker: str,
    paths: list[Path],
    expected: dict[Location, set[str]],
    tmp_path: Path,
) -> list[Diagnostic]:
    # Both checkers need explicit search paths for cross-directory reference
    # fixtures. PYTHONPATH alone is insufficient for Pyright in this layout.
    search_paths = [PACKAGE / "src", WORKSPACE / "dimensional" / "src", FIXTURES, REFERENCE.parent]
    env = {
        **os.environ,
        "MYPYPATH": os.pathsep.join(map(str, search_paths)),
        "PYTHONPATH": os.pathsep.join(map(str, search_paths)),
    }
    if checker == "mypy":
        config = tmp_path / "mypy.ini"
        config.write_text("[mypy]\n")
        command = [
            checker,
            "--config-file", str(config),
            "--strict",
            "--python-version", "3.14",
            "--no-incremental",
            "--cache-dir", str(tmp_path / "cache"),
            "--output", "json",
        ]
    else:
        config = tmp_path / "pyrightconfig.json"
        config.write_text(json.dumps({
            "pythonVersion": "3.14",
            "typeCheckingMode": "strict",
            "extraPaths": [str(path) for path in search_paths],
        }))
        command = [
            checker,
            "--project", str(config),
            "--pythonpath", sys.executable,
            "--outputjson",
        ]
    completed = subprocess.run(
        [sys.executable, "-m", *command, *map(str, paths)],
        cwd=WORKSPACE,
        env=env,
        text=True,
        capture_output=True,
        timeout=180,
    )
    # Checking negative fixtures must exit normally with code 1, and a
    # successful positive fixture run must exit with code 0. The previous
    # experiment runner compared locations only and could pass crashes.
    assert completed.returncode == bool(expected), (
        f"{checker} returned {completed.returncode}; expected {int(bool(expected))}\n"
        f"{completed.stderr}\n{completed.stdout[:12000]}"
    )
    assert not completed.stderr.strip(), f"{checker} stderr:\n{completed.stderr}"
    diagnostics: list[Diagnostic] = []
    if checker == "mypy":
        for line in completed.stdout.splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record["severity"] == "note":
                # Explanatory notes only accompany known primary diagnostics.
                continue
            assert record["severity"] == "error", record
            diagnostics.append(Diagnostic(
                (WORKSPACE / record["file"]).resolve(), record["line"],
                record["code"], record["message"],
            ))
    else:
        payload = json.loads(completed.stdout)
        assert payload["version"] == locked_version(checker)
        summary = payload["summary"]
        assert summary["filesAnalyzed"] >= len(paths), f"Checker skipped sources: {summary}"
        assert not summary["warningCount"], payload
        for record in payload["generalDiagnostics"]:
            assert record["severity"] == "error", record
            diagnostics.append(Diagnostic(
                Path(record["file"]).resolve(),
                record["range"]["start"]["line"] + 1,
                record["rule"],
                record["message"],
            ))
        assert len(diagnostics) == summary["errorCount"], payload
    return diagnostics


def assert_diagnostics(
    diagnostics: list[Diagnostic],
    expected: dict[Location, set[str]],
    checker: str,
) -> None:
    by_location: dict[Location, list[Diagnostic]] = defaultdict(list)
    for diagnostic in diagnostics:
        by_location[diagnostic.location].append(diagnostic)

    failures = [
        f"{path}:{line}: expected {sorted(codes)} but no error was reported"
        for (path, line), codes in expected.items()
        if (path, line) not in by_location
    ]
    followups = PYRIGHT_FOLLOWUPS if checker == "pyright" else set()
    for location, records in by_location.items():
        codes = expected.get(location)
        actual = {record.code for record in records}
        if codes is not None and actual & codes and not (actual - codes - followups):
            continue
        path, line = location
        details = "\n".join(f"  {r.code}: {r.message}" for r in records)
        failures.append(f"{path}:{line}: expected {sorted(codes or [])}, got:\n{details}")

    assert not failures, (
        f"{checker}: {len(failures)} mismatching diagnostic locations "
        f"({len(expected)} expected, {len(by_location)} actual)\n"
        + "\n".join(failures[:30])
    )


@pytest.mark.requires_full_dsl_typing
@pytest.mark.parametrize("checker", ["mypy", "pyright"])
def test_dsl_positive_typing_contracts(checker: str, tmp_path: Path) -> None:
    check_version(checker)
    paths = [
        *sorted(SOURCES.rglob("*.py")),
        REFERENCE,
        FIXTURES / "contract_helpers.py",
        *sorted(FIXTURES.glob("positive_*.py")),
    ]
    assert len(paths) >= 4, "No positive DSL typing fixtures found"
    # Check that no accidental negative marker can be smuggled into this gate.
    assert not expected_locations(paths, checker)
    assert_diagnostics(run_checker(checker, paths, {}, tmp_path), {}, checker)


@pytest.mark.requires_full_dsl_typing
@pytest.mark.parametrize("checker", ["mypy", "pyright"])
def test_dsl_negative_typing_contracts(checker: str, tmp_path: Path) -> None:
    check_version(checker)
    paths = sorted(FIXTURES.glob("negative_*.py"))
    assert paths, "No negative DSL typing fixtures found"
    expected = expected_locations(paths, checker)
    assert expected, "Negative fixtures have no diagnostic markers"
    # Include imported package and fixture declarations explicitly, so a
    # regression in them cannot be hidden by diagnostics at the call sites.
    sources = [
        *sorted(SOURCES.rglob("*.py")),
        REFERENCE,
        FIXTURES / "contract_helpers.py",
        *paths,
    ]
    diagnostics = run_checker(checker, sources, expected, tmp_path)
    assert_diagnostics(diagnostics, expected, checker)


@pytest.mark.parametrize("checker", ["mypy", "pyright"])
@pytest.mark.parametrize("fixture_name", ["positive_primitives.py", "negative_components.py"])
def test_primitive_typing_contracts(checker: str, fixture_name: str, tmp_path: Path) -> None:
    """Keep primitive contracts independently verifiable during the builder phase."""
    check_version(checker)
    fixture = FIXTURES / fixture_name
    expected = expected_locations([fixture], checker)
    paths = [
        *sorted(SOURCES.rglob("*.py")),
        FIXTURES / "contract_helpers.py",
        fixture,
    ]
    assert_diagnostics(run_checker(checker, paths, expected, tmp_path), expected, checker)


@pytest.mark.requires_scope
@pytest.mark.parametrize("checker", ["mypy", "pyright"])
@pytest.mark.parametrize("fixture_name", ["positive_scope.py", "negative_scope.py"])
def test_scope_typing_contracts(checker: str, fixture_name: str, tmp_path: Path) -> None:
    """Verify the typed registration boundary independently of the graph API."""
    check_version(checker)
    fixture = FIXTURES / fixture_name
    expected = expected_locations([fixture], checker)
    assert bool(expected) == fixture_name.startswith("negative_")
    paths = [
        *sorted(SOURCES.rglob("*.py")),
        FIXTURES / "contract_helpers.py",
        fixture,
    ]
    assert_diagnostics(run_checker(checker, paths, expected, tmp_path), expected, checker)


@pytest.mark.requires_wiring
@pytest.mark.parametrize("checker", ["mypy", "pyright"])
@pytest.mark.parametrize("fixture_name", ["positive_wiring.py", "negative_wiring.py"])
def test_wiring_typing_contracts(checker: str, fixture_name: str, tmp_path: Path) -> None:
    """Verify local wiring types independently of block finalization."""
    check_version(checker)
    fixture = FIXTURES / fixture_name
    expected = expected_locations([fixture], checker)
    assert bool(expected) == fixture_name.startswith("negative_")
    paths = [
        *sorted(SOURCES.rglob("*.py")),
        FIXTURES / "contract_helpers.py",
        fixture,
    ]
    assert_diagnostics(run_checker(checker, paths, expected, tmp_path), expected, checker)


@pytest.mark.requires_local_block
@pytest.mark.parametrize("checker", ["mypy", "pyright"])
@pytest.mark.parametrize("fixture_name", ["positive_block.py", "negative_block.py"])
def test_block_typing_contracts(checker: str, fixture_name: str, tmp_path: Path) -> None:
    """Verify local block finalization and reification independently of hierarchy."""
    check_version(checker)
    fixture = FIXTURES / fixture_name
    expected = expected_locations([fixture], checker)
    assert bool(expected) == fixture_name.startswith("negative_")
    paths = [
        *sorted(SOURCES.rglob("*.py")),
        FIXTURES / "contract_helpers.py",
        fixture,
    ]
    assert_diagnostics(run_checker(checker, paths, expected, tmp_path), expected, checker)


@pytest.mark.parametrize("checker", ["mypy", "pyright"])
def test_checker_harness_checks_reason_and_location(checker: str, tmp_path: Path) -> None:
    """Independent smoke check of the harness, using real checker output."""
    check_version(checker)
    path = tmp_path / "independent_smoke.py"
    path.write_text(
        'def accepts_int(value: int) -> None:\n'
        '    pass\n'
        'accepts_int("wrong")  # E[arg-type;reportArgumentType]\n'
        'accepts_int(1)\n'
    )
    expected = expected_locations([path], checker)
    diagnostics = run_checker(checker, [path], expected, tmp_path)
    assert_diagnostics(diagnostics, expected, checker)

    location = (path.resolve(), 3)
    # A diagnostic at a correct line for an unrelated reason must fail.
    with pytest.raises(AssertionError, match="mismatching diagnostic locations"):
        assert_diagnostics(diagnostics, {location: {"wrong-reason"}}, checker)
    # A correctly coded diagnostic at an unmarked imported source must fail.
    extra = Diagnostic(tmp_path / "unmarked_module.py", 3, diagnostics[0].code, "unexpected")
    with pytest.raises(AssertionError, match="mismatching diagnostic locations"):
        assert_diagnostics([*diagnostics, extra], expected, checker)
    # A marker with no diagnostic is also a failure.
    with pytest.raises(AssertionError, match="mismatching diagnostic locations"):
        assert_diagnostics([], expected, checker)
