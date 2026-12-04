"""Apply explicit device samples to the generated simulation circuit."""

from collections.abc import Mapping
from hashlib import sha256
from math import isfinite
from pathlib import Path

from InSpice.Spice.Parser.HighLevelParser import Model, SpiceSource

from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.domain.tolerance import DeviceParameter


def apply_device_variation(
    circuit, sampled: Mapping[DeviceParameter, float], includes: list[Path], models_dir: Path
) -> dict:
    include_data = {path: path.read_bytes() for path in includes}
    metadata = {
        "includes": {
            str(path): sha256(content).hexdigest() for path, content in include_data.items()
        },
        "instances": {},
    }
    if not sampled:
        return metadata

    elements = {element.name.lower(): element for element in circuit.elements}
    bjt_overrides: dict[str, dict[str, float]] = {}
    for target, value in sampled.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{target.reference}.{target.parameter} requires a positive sample")
        if target.reference not in elements:
            raise ValueError(f"Unknown device reference {target.reference!r}")
        element = elements[target.reference]
        if target.reference.startswith("q"):
            bjt_overrides.setdefault(target.reference, {})[target.parameter] = value
        else:
            if not hasattr(element, target.parameter) or getattr(element, "model", None):
                raise ValueError(f"{target.reference!r} is not an ideal passive device")
            setattr(element, target.parameter, value)

    if not bjt_overrides:
        return metadata

    catalog = PartsCatalog(models_dir)
    models: dict[str, list[tuple]] = {}
    for model in circuit.models:
        parameters = {name.lower(): model[name] for name in model.parameters}
        models.setdefault(model.name.lower(), []).append((model.model_type, parameters, None))
    for path, content in include_data.items():
        source = SpiceSource(content.decode("utf-8"), title_line=False)
        for declaration in source.circuit:
            if isinstance(declaration, Model):
                parameters = {
                    name.lower(): str(value) for name, value in declaration.parameters.items()
                }
                models.setdefault(declaration.name.lower(), []).append(
                    (declaration.type, parameters, path)
                )

    for reference, overrides in sorted(bjt_overrides.items()):
        element = elements[reference]
        base = str(element.model)
        candidates = models.get(base.lower(), [])
        if len(candidates) != 1:
            raise ValueError(f"Expected one top-level model declaration for {reference}: {base}")
        kind, parameters, path = candidates[0]
        if kind.upper() not in ("NPN", "PNP"):
            raise ValueError(f"{reference}: expected an NPN or PNP model, got {kind}")
        name = f"spicelab_trial_{reference}"
        if name in models:
            raise ValueError(f"Trial model name {name!r} conflicts with an existing model")
        model = circuit.model(name, kind, **(parameters | overrides))
        element.model = name
        part = catalog.lookup(base)
        spice = part.get("spice", {}) if part else {}
        provenance = (
            spice
            if path is not None
            and spice.get("file")
            and (models_dir / spice["file"]).resolve() == path.resolve()
            and spice["type"].casefold() == kind.casefold()
            and str(spice.get("name", "")).casefold() == base.casefold()
            else None
        )
        metadata["instances"][reference] = {
            "base": base,
            "source": str(path) if path is not None else None,
            "catalog_model": provenance,
            "declaration": str(model),
        }
    return metadata
