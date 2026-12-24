"""Write all validated sheets with deterministic filenames and explicit links."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from spicelab.domain.schematic.document import SchematicDocument
from spicelab.domain.schematic.graph import SheetLink

from .svg import save_svg


def save_bundle(
    documents: tuple[SchematicDocument, ...], links: tuple[SheetLink, ...], directory: str | Path
) -> None:
    destination = Path(directory)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    filenames = {
        document.geometry.path: f"sheet-{i:04d}.svg" for i, document in enumerate(documents)
    }
    manifest = {
        "root": documents[0].geometry.path,
        "sheets": [{"path": path, "file": name} for path, name in filenames.items()],
        "links": [
            {
                "parent_sheet": link.parent.occurrence[:-1],
                "child_sheet": link.child.occurrence,
                "interface": link.parent.interface,
            }
            for link in links
        ],
    }
    with TemporaryDirectory(prefix=".schematic-", dir=destination.parent) as staging:
        ready = Path(staging) / "bundle"
        ready.mkdir()
        for document in documents:
            save_svg(document, ready / filenames[document.geometry.path])
        (ready / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=True, indent=2) + "\n", encoding="utf-8", newline=""
        )
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        ready.rename(destination)
