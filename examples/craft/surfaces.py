"""Inspect one exported Craft drawing for possible competing draw surfaces."""

import argparse
import json
from pathlib import Path

from _sdk import craft

report = craft.surfaces.report

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--level", default="close", choices=["close", "play", "far"])
    parser.add_argument("--limit", type=int, default=5, help="owner pairs per direction (default 5)")
    opts = parser.parse_args()
    try:
        result = craft.surface_report(opts.folder, opts.level, opts.limit)
        print(json.dumps(result, indent=2))
    except (ImportError, OSError, ValueError) as exc:
        parser.error(
            f"{opts.folder}/{opts.level} unknown. Check the copy, NumPy and libvia wheel. {exc}"
        )
