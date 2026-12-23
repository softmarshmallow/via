"""Offline finishes on selected placements. The compiler sees ordinary assets and assignments."""

import argparse
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory, mkdtemp

import numpy as np
from PIL import Image, __version__ as pillow
import via
from via import host

import art


measure = via.library("appearance.measure")
placement = via.library("appearance.placement")
recovery = via.library("appearance.recovery")
delivery = via.library("appearance.delivery")

WEST, MIDDLE, PLAIN = PANELS = ("west", "row#middle", "plain")
CAPS = ("west_cap", "middle_cap")
STEP = Path(__file__).parent / "steps/row.py"
PROBES = ((-500, 0), (500, 0))


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def digest(data):
    return sha256(data).hexdigest()


@dataclass(frozen=True)
class Panel:
    game: str = "compass"
    collision: str = "none"
    detail: bool = False
    thickness_mm: int = 125

    def binding(self, image):
        if not re.fullmatch("[a-z][a-z0-9_]*", self.game) or self.thickness_mm <= 0:
            raise ValueError("Supply a valid gameplay tag and a positive thickness.")
        models = (art.panel(image, self.thickness_mm),)
        if self.detail:
            with Image.open(BytesIO(image)) as face:
                small = face.resize((128, 128), Image.Resampling.BOX)
            models += (art.panel(art.png(np.asarray(small)), self.thickness_mm),)
        return placement.Binding(models, self.game, self.collision)


@dataclass(frozen=True)
class Drawing:
    # Ordinary placements use their supplied bake, even after the cover moves.
    selected: tuple = ()
    dx: tuple = (0, 0)
    stains: tuple = (True, True, True)
    pairing: tuple = CAPS
    accepts_asset: bool = True
    middle: Panel = Panel()
    rays: tuple = ((0, 0, 1), (0, 0, 1))
    raised: bool = False

    def __post_init__(self):
        if (not set(self.selected) <= {WEST, MIDDLE} or len(set(self.selected)) != len(self.selected)
                or len(self.dx) != 2 or any(type(x) is not int for x in self.dx)
                or len(self.stains) != 3 or any(x is not None and type(x) is not bool for x in self.stains)
                or len(self.pairing) != 2 or len(self.rays) != 2):
            raise ValueError("Choose the west or middle panel once, with its pairing and history.")


@dataclass(frozen=True)
class Result:
    path: Path
    report: dict


@lru_cache(maxsize=1)
def stock():
    # The ordinary copy already has this image. It never samples a checked world.
    edge = tuple(abs((i+.5)*2000/art.SIZE - 1000) > 600 for i in range(art.SIZE))
    return art.finish(edge, edge, True)


def choices(panels):
    # Reserve the ordinary asset first. An edit to a selected panel cannot rename it.
    names = {PLAIN: "panel", WEST: "exposed", MIDDLE: "middle"}
    planned = placement.share({k: (names[k], panels[k]) for k in names if k in panels})
    return {k: planned[k] for k in PANELS if k in planned}


def write_models(path, panels, ids):
    models = path / "models"
    models.mkdir()
    lines = ['root = "models"', '[material.slate]', 'colour = [0.085, 0.104, 0.115]']
    for key, binding in sorted({ids[k]: panels[k] for k in ids}.items()):
        (models / f"{key}.glb").write_bytes(binding.models[0])
        lines.extend(("", f"[asset.{key}]", f'file = "{key}.glb"', 'pivot = "origin"',
                      f'collision = "{binding.collision}"', f'tags = ["{binding.game_identity}"]'))
        if len(binding.models) == 2:
            (models / f"{key}_far.glb").write_bytes(binding.models[1])
            lines.append(f'detail = ["{key}_far.glb"]')
    return lines


def write_scene(path, drawing, panels, ids):
    path.mkdir()
    lines = write_models(path, panels, ids)
    if drawing.raised:
        lines = [line if line != 'pivot = "origin"' else line+"\nsink = -0.125" for line in lines]
    height = 2.625 if drawing.raised else 2.5
    lines.extend(("", "[asset.cap]", 'primitive = "box"', "size = [1.2, 1.2, 0.08]",
                  'solidity = "none"', f"sink = {-height}"))
    (path / "pack.toml").write_text("\n".join(lines)+"\n", encoding="utf-8", newline="\n")
    world = ['name = "landing"', 'extent = [0, 0, 16, 16]', 'resolution = 1', 'pack = "pack.toml"',
             '[field.height]', 'role = "surface"', 'base = 0',
             '[field.ground]', 'role = "material"', 'type = "weights"',
             '[field.ground.then.slate]', 'paint = "slate"']
    for key, x, asset in ((WEST, 5400, ids[WEST]), (PLAIN, 10600, ids[PLAIN]),
                          (CAPS[0], 5400+drawing.dx[0], "cap"), (CAPS[1], 8000+drawing.dx[1], "cap")):
        world.extend(("", f"[instance.{key}]", f'asset = "{asset}"', f"at = [{x/1000}, 8]",
                      "face = 0" if key in CAPS else "face = 180"))
    option = f', panel = "{ids[MIDDLE]}"' if drawing.accepts_asset else ""
    world.extend(("", "[step.row]", 'when = "generate"', 'command = ["python", "-m", "viasdk", "steps/row.py"]',
                  'worker = true', 'params = { start = 5400, pitch = 2600'+option+' }'))
    (path / "world.toml").write_text("\n".join(world)+"\n", encoding="utf-8", newline="\n")
    (path / "steps").mkdir()
    producer = STEP if drawing.accepts_asset else STEP.with_name("fixed.py")
    (path / "steps/row.py").write_bytes(producer.read_bytes())


def command(*args):
    subprocess.run([sys.executable, "-IB", "-m", "via", *args], check=True, capture_output=True, text=True)


def checked(path, store, trust):
    command("pack", "check", path / "pack.toml")
    if trust:
        command("trust", path / "world.toml", "--yes")
    build = host.build(path / "world.toml", out=path / "build", store=store)
    data = build.path / "instances"
    names = (data / "names.txt").read_text(encoding="utf-8").splitlines()
    cols = {k: np.load(data / (k+".npy"), allow_pickle=False) for k in ("x", "y", "z", "face", "scale", "tint")}
    rows = {}
    for chunk in build.manifest["chunks"]:
        for key, (start, count) in chunk.get("instances", {}).items():
            asset = build.manifest["assets"][key]
            facts = digest(encode({k: v for k, v in asset.items() if k != "files"}))
            files = tuple(f["path"]+":"+digest((path / "models" / f["path"]).read_bytes())
                          for f in asset["files"])
            for i in range(start, start+count):
                x, y, z, face, scale, tint = [c[i].item() for c in cols.values()]
                pose = placement.Pose(xy_mm=(x, y), z_m=z, face_mdeg=face, scale=scale)
                if names[i] in rows:
                    raise ValueError("Duplicate full instance name")
                rows[names[i]] = placement.Instance(key, pose, tint, facts, files)
    return build, {k: rows[k] for k in names}


def geometry(build, rows, name, cover, ray):
    """These drawings use level, axis-aligned, solid squares with known top and underside."""
    panel, cap = rows[name], rows[cover]
    assets = build.manifest["assets"]
    top, roof = assets[panel.asset], assets[cap.asset]
    if (top["bounds"][:2] != [-1, -1] or top["bounds"][3:] != [1, 1, 0]
            or roof["primitive"] != "box" or roof["bounds"] != [-.6, -.6, 0, .6, .6, .08]
            or panel.pose.face_mdeg != 180000 or cap.pose.face_mdeg != 0
            or panel.pose.scale != 1 or cap.pose.scale != 1):
        raise ValueError("This drawing needs its declared top and rectangular underside.")
    x, y, z = panel.pose.world_mm(placement.asset_mm((0, 0, 0), top["to_asset"]))
    u, v, w = cap.pose.world_mm((0, 0, 0))
    # The authored placements here are whole millimetres. Only undo the f32 storage error.
    gap = w-z
    if abs(gap-round(gap)) > .001 or gap <= 0:
        raise ValueError("Check the authored vertical gap.")
    gap = round(gap)
    centre = (int(u-x), int(v-y))
    blocker = measure.Cover(measure.Rectangle(centre, (600, 600)), gap)
    surface = measure.Surface(source=name, revision=build.id, domain="panel top", frame="east north")
    opened = [int(surface.directional_visibility(point, [ray], [1], [blocker]).open_fraction)
              for point in PROBES]
    return dict(cover=cover, centre_mm=centre, gap_mm=gap, open=opened)


@lru_cache(maxsize=24)
def bake(centre, gap, ray, saved):
    """A single parallel ray and a solid axis-aligned rectangle separate into two 1D tests."""
    surface = measure.Surface(source="landing", revision="compass-1", domain="panel top", frame="east north")
    blocker = measure.Cover(measure.Rectangle(centre, (600, 600)), gap)

    def open_at(point):
        return bool(surface.directional_visibility(point, [ray], [1], [blocker]).open_fraction)

    x, y, z = ray
    u, v = centre[0]-gap*x/z, centre[1]-gap*y/z
    axis = [(i+.5)*2000/art.SIZE-1000 for i in range(art.SIZE)]
    return art.finish(tuple(open_at((t, v)) for t in axis), tuple(open_at((u, -t)) for t in axis), saved)


def source_revision(drawing, name, rows, facts, recipe):
    i = PANELS.index(name)
    return digest(encode([name, asdict(rows[name]), asdict(rows[drawing.pairing[i]]), facts,
                          drawing.stains[i], drawing.rays[i], recipe]))


def prepare(drawing, source, rows, panels, report, permission):
    for i, name in enumerate(PANELS[:2]):
        if name not in drawing.selected:
            continue
        cover = drawing.pairing[i]
        if cover not in rows or cover not in CAPS:
            report["issues"][name] = "missing_pairing"
            continue
        if name == MIDDLE and not drawing.accepts_asset:
            report["issues"][name] = "no_authorised_assignment"
            continue
        ray = drawing.rays[i]
        try:
            facts = geometry(source, rows, name, cover, ray)
        except measure.GeometryError as exc:
            report["issues"][name] = exc.reason
            continue
        report["source"][name] = facts
        saved = drawing.stains[i]
        identity = source_revision(drawing, name, rows, facts, report["recipe"])
        report["sources"][name] = identity
        output = name+".model"

        def prepare_model(_):
            tile = bake(facts["centre_mm"], facts["gap_mm"], ray, bool(saved))
            panels[name] = (drawing.middle if name == MIDDLE else Panel()).binding(tile)
            report["prepared"].append(name)
            return True

        status = recovery.review(source=identity, part=name, relationship="stain",
                                 matches=int(saved is True), removed=saved is False,
                                 permission=permission, outputs=(output,), affected=(output,),
                                 depends={}, verify=prepare_model)
        if status.held:
            report["issues"][name] = status.reason
        if status.omissions:
            report["omissions"].append(name+".stain")


def recheck(drawing, source_rows, panels, ids, candidate, rows, report):
    intended = source_rows.copy()
    for name in PANELS:
        key = ids[name]
        files = tuple(key+suffix+".glb:"+digest(data) for suffix, data in zip(("", "_far"), panels[name].models))
        intended[name] = replace(source_rows[name], asset=key, contents=files)
    issues = report["issues"]
    for name, reason in placement.differences(intended, rows).items():
        affected = [k for k, data in report["source"].items() if data["cover"] == name]
        for owner in affected or [name]:
            issues[owner] = reason
    for name, before in report["source"].items():
        try:
            after = geometry(candidate, rows, name, before["cover"], drawing.rays[PANELS.index(name)])
        except (KeyError, ValueError):
            issues[name] = "missing_geometry"
            continue
        report["candidate"][name] = after
        if before != after:
            issues[name] = "assignment_drift"
        elif report["sources"][name] != source_revision(drawing, name, source_rows, after, report["recipe"]):
            issues[name] = "changed_inputs"


def request(folder, drawing, *, requested=False, **options):
    if requested:
        return rebuild(folder, drawing, **options)
    previous = delivery.selected(folder)
    return Result(previous.path if previous else None, dict(prepared=[]))


def rebuild(folder, drawing, *, permission=None, trust=False):
    """Build a source and candidate separately. Only a verified scene can replace the last one."""
    folder = Path(folder).absolute()
    folder.mkdir(parents=True, exist_ok=True)
    report = dict(recipe=["compass-1", art.SIZE, art.GRAIN_SEED, via.__version__, np.__version__, pillow],
                  prepared=[], sources={}, source={}, candidate={}, omissions=[], issues={},
                  drawing=asdict(drawing), permission=asdict(permission) if permission else None)
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        store = os.environ.get("VIA_DEV_STORE", base / "store")
        panels = {k: (drawing.middle if k == MIDDLE else Panel()).binding(stock()) for k in PANELS}
        write_scene(base / "source", drawing, panels, choices(panels))
        source, rows = checked(base / "source", store, trust)
        report["source_build"] = source.id
        report["source_order"] = [k for k in rows if k in PANELS]
        prepare(drawing, source, rows, panels, report, permission)
        ids = choices(panels)
        candidate = base / "candidate"
        if not report["issues"]:
            write_scene(candidate, drawing, panels, ids)
            for name, key in ids.items():
                for suffix, _ in zip(("", "_far"), panels[name].models):
                    if not (candidate / "models" / (key+suffix+".glb")).is_file():
                        report["issues"][name] = "missing_binding"
        if not report["issues"]:
            build, actual = checked(candidate, store, trust)
            report["candidate_build"] = build.id
            recheck(drawing, rows, panels, ids, build, actual, report)
        report["assignments"] = {k: v for k, v in ids.items() if k not in report["issues"]}
        report["available"] = [k+".model" for k in PANELS if k not in report["issues"]]
        report["held"] = [k+".model" for k in PANELS if k in report["issues"]]
        if report["issues"]:
            report["held"].append("combined_scene")
            previous = delivery.selected(folder)
            report["earlier"] = previous.source if previous else None
            report["remedy"] = "Check the named input, assignment and bound file before the next rebuild."
            attempt = Path(mkdtemp(prefix="incomplete-", dir=folder))
            if report["assignments"]:
                lines = write_models(attempt, panels, report["assignments"])
                pack = attempt / "standalone.toml"
                pack.write_text("\n".join(lines)+"\n", encoding="utf-8", newline="\n")
                command("pack", "check", pack)
            (attempt / "report.json").write_bytes(encode(report))
            return Result(attempt, report)
        report["available"].append("combined_scene")
        files = {"report.json": encode(report)}
        for name in ("models", "steps", "world.toml", "pack.toml", "build"):
            source = candidate / name
            for item in sorted(source.rglob("*")) if source.is_dir() else [source]:
                if item.is_file():
                    files[item.relative_to(candidate).as_posix()] = item.read_bytes()

    def verify(path):
        command("pack", "check", path / "pack.toml")
        return host.check(path / "build").id == report["candidate_build"]

    chosen = delivery.select(folder, source=digest(files["report.json"]), files=files, verify=verify)
    return Result(chosen.path, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--trust", action="store_true", help="trust the reviewed steps/row.py for these builds")
    parser.add_argument("--select", nargs="+", choices=[WEST, MIDDLE], default=[])
    parser.add_argument("--west", type=int, metavar="MM", default=0)
    parser.add_argument("--middle", type=int, metavar="MM", default=0)
    parser.add_argument("--clean-middle", action="store_true")
    parser.add_argument("--raised", action="store_true", help="raise the panels and covers together by 125 mm")
    parser.add_argument("--rebuild", action="store_true", help="apply the requested drawing offline")
    args = parser.parse_args()
    try:
        drawing = Drawing(dx=(args.west, args.middle), selected=tuple(args.select), raised=args.raised,
                          stains=(True, not args.clean_middle, True))
        result = request(args.folder, drawing, requested=args.rebuild, trust=args.trust)
        if not result.path:
            parser.error("No earlier scene. Use --rebuild to prepare the drawing.")
        print(result.path)
        if result.report.get("held"):
            raise SystemExit("Incomplete. See report.json.")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(getattr(exc, "stderr", None) or str(exc))


if __name__ == "__main__":
    main()
