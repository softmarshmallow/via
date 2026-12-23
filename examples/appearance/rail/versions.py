"""Select a complete painted rail in a new or existing local output directory."""

import argparse
from dataclasses import asdict, replace as change
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image
import via
from via import host

import replace_rail as rail


delivery = via.library("appearance.delivery")


def revision(drawing, seed):
    if seed is None:
        return drawing.source
    if not isinstance(seed, str) or not seed.strip():
        raise ValueError("Name the wear seed.")
    return sha256(rail.encode(["rail-nick-1", drawing.source, seed])).hexdigest()


def nick(drawing, seed):
    """A named optional nick on the lower painted edge. The saved stroke stays fixed."""
    if seed is None:
        return drawing
    x = 12 + int.from_bytes(sha256(seed.encode()).digest()[:4], "big") % 224
    mask = drawing.finish.shallow
    mask = change(mask, data=rail.select(mask.data, [(x, x+4)], 7, 9))
    return change(drawing, finish=change(drawing.finish, shallow=mask))


def selected_stock(folder):
    current = delivery.selected(folder)
    if current is not None:
        return json.loads((current.path / "artwork.json").read_bytes())["stock"]


def check_channels(path, drawing, levels):
    """Check each bound image against the drawing, independently of the file writer."""
    face = rail.pixels(drawing.finish.image())
    wood, end = rail.pixels(drawing.finish.wood), rail.pixels(drawing.end)
    for level in levels:
        folder = path / level
        if (folder / "rail.gltf").read_bytes() != drawing.geometry:
            raise delivery.Held("changed_binding", level)
        front = face if level == "close" else face.resize((504, 84), Image.Resampling.NEAREST)
        for name, want in (("face", front), ("wood", wood), ("left", end), ("end", end)):
            data, _ = rail.read_png(folder / (name+".png"), want.size)
            if data != want.tobytes():
                raise delivery.Held("changed_contents", f"{level}/{name}.png")


def replace(folder, drawing, *, seed=None, permission=None, far_only=False, candidate=None):
    """Reconstruct the request from the drawing, including on retry and undo."""
    source = revision(drawing, seed)
    levels = ("far",) if far_only else ("close", "far")
    outputs = levels if far_only else (*levels, "pair", "scene")
    target = Path(folder) / "distant" if far_only else Path(folder)
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        intended = nick(drawing, seed)
        files = {}

        def prepare(name):
            try:
                members = rail.stage_output(stage, intended, name)
            except (ValueError, subprocess.CalledProcessError, OSError) as exc:
                raise delivery.Held("invalid_delivery", name) from exc
            for member in members:
                item = stage / member
                for path in sorted(item.rglob("*")) if item.is_dir() else [item]:
                    if path.is_file():
                        files[path.relative_to(stage).as_posix()] = path.read_bytes()
            return True

        review = rail.recovery.review(source=source, part="rail", relationship=drawing.relationship,
                                      matches=drawing.matches, removed=drawing.removed,
                                      outputs=outputs, affected=levels, depends={} if far_only else rail.DEPENDS,
                                      permission=permission, verify=prepare)
        if review.held:
            raise delivery.Held(review.reason, drawing.relationship)
        if far_only:
            files["pack.toml"] = (stage / "far.toml").read_bytes()
        files["artwork.json"] = rail.encode(dict(drawing.inputs, seed=seed, revision=source,
                                                 relationship=drawing.relationship,
                                                 omissions=[asdict(p) for p in review.omissions]))

    def verify(path):
        try:
            rail.check_pack(path / "pack.toml")
            expected = '[asset.door_rail]\nfile = "far/rail.gltf"\n' if far_only else rail.PACK
            if (path / "pack.toml").read_text(encoding="utf-8") != expected:
                return False
            check_channels(path, intended, levels)
            if not far_only:
                if (path / "world.toml").read_text(encoding="utf-8") != rail.WORLD:
                    return False
                build = host.check(path / "build")
                bound = build.manifest["assets"]["door_rail"]["files"]
                if [f["path"] for f in bound] != ["close/rail.gltf", "far/rail.gltf"]:
                    return False
        except delivery.Held:
            raise
        except (KeyError, ValueError, subprocess.CalledProcessError, OSError):
            return False
        return True

    return delivery.select(target, source=source, files=files, candidate=candidate, verify=verify)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--show", action="store_true", help="print the selected directory and exit")
    parser.add_argument("--original", action="store_true", help="start with or restore the walnut")
    parser.add_argument("--offset", type=int, metavar="MM", help="move the saved stroke onto the ash")
    parser.add_argument("--seed", help="add one small nick at a repeatable position")
    parser.add_argument("--candidate", type=Path, help="check this prepared directory against the drawing")
    args = parser.parse_args()
    try:
        if args.show:
            current = delivery.selected(args.folder)
            if not current:
                parser.error("No complete revision has been selected.")
        else:
            if args.original and args.offset is not None:
                parser.error("Give an offset only for replacement stock.")
            drawing = rail.original() if args.original else rail.replacement(
                offsets=() if args.offset is None else (args.offset,))
            try:
                current = replace(args.folder, drawing, seed=args.seed, candidate=args.candidate)
            except delivery.Held as exc:
                earlier = delivery.selected(args.folder)
                remedy = ("Place the saved stroke with --offset MM or restore --original."
                          if exc.reason in ("missing", "ambiguous") else
                          "Check the bound files and rebuild the pair from the drawing.")
                report = dict(job="incomplete", source=revision(drawing, args.seed), part="rail",
                              earlier=earlier.source if earlier else None, relationship=drawing.relationship,
                              reason=exc.reason, member=exc.member, held=["close", "far", "pair", "scene"],
                              remedy=remedy)
                print(json.dumps(report, sort_keys=True), file=sys.stderr)
                raise SystemExit(1)
        print(current.path)
    except (OSError, ValueError) as exc:
        parser.error(f"{exc}. Check the drawing and bound files. Use --show for the earlier revision.")


if __name__ == "__main__":
    main()
