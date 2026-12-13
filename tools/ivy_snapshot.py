"""Package the standalone climbing ivy modeller and its neutral atlas."""

import argparse
import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "LICENSE",
    "lib/packs/vegetation/materials/ivy029-neutral.png",
    "lib/packs/vegetation/materials/ivy029.md",
    "lib/vegetation/appearance/__init__.py",
    # The appearance namespace imports broadleaf alongside ivy.
    "lib/vegetation/appearance/_bark_collars.py",
    "lib/vegetation/appearance/_bark_png.py",
    "lib/vegetation/appearance/_broadleaf.py",
    "lib/vegetation/appearance/_junctions.py",
    "lib/vegetation/appearance/_mesh.py",
    "lib/vegetation/appearance/ivy.py",
    "lib/vegetation/appearance/materials.py",
    "lib/vegetation/growth/__init__.py",
    "lib/vegetation/growth/climbing.py",
)


def snapshot():
    """Hash exact source bytes and omit local paths, ownership and timestamps."""
    files = {name: (ROOT / name).read_bytes() for name in FILES}
    manifest = {
        "name": "via-ivy-sdk",
        "version": 2,
        "license": "MIT",
        "atlas_license": "CC0-1.0",
        "finishes": ["matte", "flat-control", "atlas", "tintable"],
        "files": {key: hashlib.sha256(data).hexdigest() for key, data in files.items()},
    }
    files["manifest.json"] = (
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    ).encode()
    output = io.BytesIO()
    with (
        gzip.GzipFile(fileobj=output, mode="wb", mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as tar,
    ):
        for name, data in sorted(files.items()):
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            tar.addfile(entry, io.BytesIO(data))
    return output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = snapshot()
    args.output.write_bytes(payload)
    print(hashlib.sha256(payload).hexdigest(), args.output)
