"""The declaration package is independent of consumers and concrete circuits."""

import ast
from pathlib import Path


def test_circuit_source_does_not_import_consumers_or_concrete_circuits() -> None:
    source = Path(__file__).resolve().parents[2] / "src" / "circuit"
    forbidden = {
        "spicelab",
        "spicelab_schematic",
        "spicelab_simulation",
        "electronics",
        "skidl",
        "InSpice",
        "PySpice",
        "bblayout",
        "matplotlib",
        "pcbnew",
    }
    violations = []
    for path in sorted(source.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules = [node.module]
            else:
                continue
            for module in modules:
                if module.split(".")[0] in forbidden:
                    violations.append(f"{path.relative_to(source)}:{node.lineno}: {module}")
    assert not violations, "\n".join(violations)
