"""Build and select an editable Bellport site using the installed wheel."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import via

try:
    from via import host
except ImportError as exc:
    raise SystemExit(
        "Bellport requires an installed wheel with via.host (libvia 1.0.0a2 or later). See README.md."
    ) from exc

ROOT = Path(__file__).resolve().parent
GAME = ROOT / "game"
OUT = GAME / "builds"


def fairlead(tmp):
    """The wheel host owns the partition. Send the actual cut list as an input."""
    boundary = via.library("masonry.boundary")
    surface = boundary.Panel("lid", "cut", (-992000, -450000, 992000, 450000))
    shoe = boundary.Panel("insert", "iron", (-585000, -301000, 585000, 301000))
    pieces = [
        [int(piece.owner == "insert"), *piece.bounds_um]
        for piece in boundary.partition(surface, [shoe])
    ]
    path = Path(tmp) / "fairlead.toml"
    path.write_text(
        "[step.buildings.params]\nfairlead = " + json.dumps(pieces) + "\n",
        encoding="utf-8",
    )
    return str(path)


def prepare(change="base", trust=False, *, inspect=None, review_dir=None):
    os.chdir(ROOT)
    # Check for the same review library used by the comparison tool.
    via.library("review.surfaces")
    for name in (
        "VIA_LIB",
        "VIA_ROOT",
        "VIA_PYTHON",
        "VIA_BIN",
        "VIA_WHEEL_PYTHON",
        "PYTHONPATH",
        "PYTHONHOME",
    ):
        os.environ.pop(name, None)
    profile = ROOT / ".via/profile"
    profile.mkdir(parents=True, exist_ok=True)
    os.environ["VIA_CONFIG_DIR"] = str(profile)
    loader = via.runtime_path() / "integrations/godot/addons/via_loader"
    dest = GAME / "addons/via_loader"
    if not dest.exists():
        shutil.copytree(loader, dest)
    for f in loader.iterdir():
        if (
            not (dest / f.name).is_file()
            or f.read_bytes() != (dest / f.name).read_bytes()
        ):
            raise SystemExit(
                "Save reader edits and prepare a clean copy with this wheel"
            )
    if trust:
        subprocess.run(
            [sys.executable, "-IB", "-m", "via", "trust", "world.toml", "--yes"],
            check=True,
        )
    OUT.mkdir(exist_ok=True)
    (OUT / ".gdignore").touch()
    pointer = OUT / "current.txt"
    old = OUT / pointer.read_text().strip() if pointer.exists() else None
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        changes = (
            []
            if change == "base"
            else [fairlead(tmp) if change == "fairlead" else change]
        )
        result = host.build(
            ROOT / "world.toml",
            out=Path(tmp) / "site",
            changes=changes,
            against=old,
            store=os.getenv("VIA_DEV_STORE", ROOT / ".via/store"),
            timeout=120,
        )
        for name in ("buildings", "spans"):
            if name not in result.manifest["exports"]:
                raise SystemExit(f"Missing {name}. Review steps then use --trust.")
        folder = OUT / result.id / "site"
        if not folder.exists():
            folder.parent.mkdir(exist_ok=True)
            result.path.rename(folder)
        else:
            host.check(folder)
        town = json.loads((folder / "export/buildings/town.json").read_bytes())
        if "passage" in town:
            if str(ROOT) not in sys.path:
                sys.path.insert(0, str(ROOT))
            from passage import check_site

            check_site(folder, review_dir or folder.parent / "passage", town["passage"])
        if inspect is not None:
            inspect(folder)
        selection = Path(tmp) / "current.txt"
        selection.write_text(result.id + "/site\n")
        selection.replace(pointer)
        print(change, result.id, result.diagnostics["counts"])
        for record in result.diagnostics["diagnostics"]:
            print(record["code"], record["message"])
        return folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trust", action="store_true")
    parser.add_argument("--change", default="base")
    parser.add_argument("--review-dir", type=Path, help="Saffron inspection output")
    args = parser.parse_args()
    try:
        prepare(args.change, args.trust, review_dir=args.review_dir)
    except host.CommandError as err:
        print(
            json.dumps(err.diagnostics) if err.diagnostics else err.stderr,
            file=sys.stderr,
        )
        raise SystemExit(1)
