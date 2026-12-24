"""Command line entry point for drawing a Python circuit declaration."""

import argparse
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import TypeIs

from spicelab_schematic import HierarchyMode, draw

from circuit import Block, BlockInstance, Reified


def _is_instance(value: object) -> TypeIs[BlockInstance[object]]:
    return isinstance(value, Reified) and isinstance(value.definition, Block)


def _select_circuit(
    exports: dict[str, object], requested: str | None, default_name: str
) -> BlockInstance[object]:
    if requested is not None:
        if requested not in exports:
            raise ValueError(f"No object named {requested!r} in the circuit file")
        name, value = requested, exports[requested]
        if callable(value):
            value = value()
    else:
        circuit = exports.get("circuit")
        if isinstance(circuit, Block) or _is_instance(circuit):
            name, value = "circuit", circuit
        else:
            candidates = {
                name: value
                for name, value in exports.items()
                if not name.startswith("_") and (isinstance(value, Block) or _is_instance(value))
            }
            if len(candidates) != 1:
                if candidates:
                    names = ", ".join(candidates)
                    raise ValueError(f"Select a circuit with --object from: {names}")
                raise ValueError(
                    "Expose a Block or BlockInstance at module scope, "
                    "or select a zero-argument factory with --object"
                )
            name, value = next(iter(candidates.items()))

    if isinstance(value, Block):
        return value.instantiate(default_name if name == "circuit" else name)
    if _is_instance(value):
        return value
    raise TypeError(f"{name!r} must be a Block or BlockInstance, or return one")


def _load_circuit(path: Path, requested: str | None) -> BlockInstance[object]:
    if path.suffix != ".py" or not path.is_file():
        raise ValueError(f"Expected a Python circuit file, got {path}")
    module_name = "_spicelab_circuit_input"
    spec = spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")

    module = module_from_spec(spec)
    previous_module = sys.modules.get(module_name)
    previous_path = sys.path
    sys.modules[module_name] = module
    sys.path = [str(path.parent), *previous_path]
    try:
        spec.loader.exec_module(module)
        return _select_circuit(vars(module), requested, path.stem.replace(".", "_"))
    except SystemExit as error:
        raise ValueError(f"The circuit file exited while loading ({error.code!r})") from error
    finally:
        sys.path = previous_path
        if previous_module is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous_module


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="spicelab-draw",
        description="Draw a circuit from a Python file using the Spicelab schematic renderer.",
    )
    parser.add_argument("file", type=Path, help="Python file to load")
    parser.add_argument("--object", help="Name of a Block, BlockInstance, or zero-argument factory")
    parser.add_argument("-o", "--output", type=Path, help="SVG filename or bundle directory")
    parser.add_argument("--bundle", action="store_true", help="Export all hierarchical sheets")
    args = parser.parse_args(argv)
    source = args.file.resolve()
    output = args.output
    if output is None:
        output = (
            source.with_name(f"{source.stem}-sheets") if args.bundle else source.with_suffix(".svg")
        )

    try:
        if output.resolve() == source:
            raise ValueError("Choose an output path different from the circuit file")
        circuit = _load_circuit(source, args.object)
        hierarchy = HierarchyMode.SHEETS if args.bundle else HierarchyMode.ROOT_ONLY
        result = draw(circuit, hierarchy=hierarchy)
        if args.bundle:
            result.save_bundle(output)
        else:
            result.save(output)
    except Exception as error:
        print(f"{parser.prog}: {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
