"""Review two exports of a Craft drawing. Run with ordinary Python, no Blender."""

import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path


def digest(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(text.encode()).hexdigest()


def verify(model, receipt):
    """Bind both directions. A geometry-only digest would miss an owner rename."""
    failure = "Unknown or stale Craft records. Re-export the model and its JSON together."
    if not isinstance(receipt, dict) or receipt.get("sha256") != sha256(model).hexdigest():
        raise ValueError(failure)
    size = struct.unpack_from("<I", model, 12)[0]
    doc = json.loads(model[20 : 20 + size])
    records = {k: v for k, v in receipt.items() if k != "sha256"}
    if doc.get("extras", {}).get("craft") != digest(records):
        raise ValueError(failure)
    return doc, 28 + size


def load(folder, level="close"):
    """Only this example's own paired files carry local construction evidence."""
    try:
        model = (folder / (level + ".glb")).read_bytes()
        receipt = json.loads((folder / (level + ".json")).read_text())
        verify(model, receipt)
        if receipt["level"] != level:
            raise ValueError(f"Expected the {level} copy. Re-export this level.")
    except (OSError, ValueError) as error:
        raise ValueError(f"{folder}/{level} unknown. Re-export the drawing. {error}") from error
    return receipt


def compare(before, after, *, protected=()):
    """Compare verified records by owner. A part can change in several ways."""
    if before["level"] != after["level"]:
        raise ValueError("Different detail levels. Compare the same copy across edits.")
    report = {}
    for group in ("parts", "mounts"):
        a, b = before[group], after[group]
        edits = {}
        for name in sorted(a.keys() | b.keys()):
            if name not in a or name not in b:
                edits[name] = {"added" if name in b else "removed": True}
                continue
            old, new = a[name], b[name]
            if old == new:
                continue
            edit = {}
            if old["at_mm"] != new["at_mm"]:
                edit["moved_mm"] = [y - x for x, y in zip(old["at_mm"], new["at_mm"], strict=True)]
            if group == "parts":
                if old.get("rotation") != new.get("rotation"):
                    edit["rotated"] = True
                if old["shape"] != new["shape"]:
                    edit["reshaped"] = True
                if old["shading"] != new["shading"]:
                    edit["reshaded"] = True
                if old["finish"] != new["finish"] or old["material"] != new["material"]:
                    edit["refinished"] = True
            edits[name] = edit
        report[group] = edits
    for name in sorted(protected):
        if name not in before["parts"]:
            raise ValueError(f"{name} missing from the baseline. Check the protected name.")
        if name in report["parts"]:
            edit = report["parts"][name]
            reason = f"moved {edit['moved_mm']} mm" if "moved_mm" in edit else ", ".join(edit)
            raise ValueError(f"{name} {reason}. Restore this protected part.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--level", choices=("close", "play", "far"), default="close")
    parser.add_argument(
        "--protect", action="append", default=[], metavar="PART", help="require a fixed part"
    )
    args = parser.parse_args()
    try:
        before = load(args.before, args.level)
        after = load(args.after, args.level)
        print(json.dumps(compare(before, after, protected=args.protect), indent=2))
    except ValueError as error:
        parser.error(str(error))
