"""Author and review the workshop sills with the installed library. Run after prepare.py."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess

import via

GAME = Path(__file__).resolve().parent / "game"
TICK = 15625  # 1/64 m. Every dimension and workshop translation survives the native float mesh.
skin = via.library("masonry.boundary")
review = via.library("review.surfaces")


def design(shift=0):
    def panel(owner, finish, *bounds):
        return skin.Panel(owner, finish, tuple(c * TICK for c in bounds))

    shelf = panel("shelf", "sand", 0, 0, 80, 32)
    slabs = [panel("lower", "lagoon", 8, 4, 72, 12),
             panel("middle", "ember", 16, 12, 64, 20),
             panel("crown", "lagoon", 24 + shift, 20, 56 + shift, 28),
             panel("key", "sand", 0, 12, 8, 20)]
    return shelf, slabs


def panels(shift=0, *, broken=False):
    shelf, slabs = design(shift)
    pieces = [shelf, *slabs] if broken else skin.partition(shelf, slabs)
    return [[p.owner, p.material, *(n // TICK for n in p.bounds_um)] for p in pieces]


def source():
    rows = ",\n".join("\t" + json.dumps(row) for row in panels())
    return ("extends RefCounted\n## Workshop finish in 1/64 m. Rebuild with review_surfaces.py --bake.\n"
            "\nconst PANELS := [\n" + rows + "\n]\n")


def expected(rows, bay):
    # Independently compare installed generator output to the actual front-wound ArrayMesh.
    x0 = 17500000 + 3000000 * bay
    for owner, finish, *bounds in rows:
        piece = skin.Panel(owner, finish, tuple(n * TICK for n in bounds))
        for tri in piece.triangles_um():
            yield owner, finish, tuple((x0 + x, 31500000 + y, 3875000) for x, y, _ in tri)


def inspect(data, variants):
    result = {}
    assert data["screened"] == data["broken"]
    board = [review.Face("screen", str(i), tri) for i, tri in enumerate(data["board"])]
    assert len(board) == 12
    assert {p for face in board for p in face.vertices_um} == {
        (18125000 + x, 31250000 + y, 4125000 + z)
        for x in (-187500, 187500) for y in (-31250, 31250) for z in (-375000, 375000)}
    for case, rows in variants.items():
        instances = data[case]
        assert sorted(instances) == [f"bays#r{i}" for i in range(len(instances))]
        assert len(instances) in (3, 4)
        faces = {}
        draws = {}
        for bay, name in enumerate(sorted(instances)):
            actual = []
            for record in instances[name]:
                owner, finish, surface, ordinal, points, cull = record
                face = review.Face(name + "/Sill", f"{finish}/{ordinal}/{owner}", points,
                                   material=finish, batch=f"{name}/{surface}")
                faces[face.ref] = face
                draws[face.ref] = review.Draw(cull)
                if finish != "apron":
                    actual.append((owner, finish, face.vertices_um))
            assert sorted(actual) == sorted(expected(rows, bay)), (name, case)
            rim = [item for item in instances[name] if item[1] == "apron"]
            assert len(rim) == 8 and rim == [item for item in data["ready"][name] if item[1] == "apron"]
        hits = list(review.overlaps(faces.values()))
        result[case] = []
        for hit in hits:
            a, b = faces[hit.first], faces[hit.second]
            assert hit.reason == "coplanar" and not hit.opposed
            assert a.source == b.source and review.compatibility(hit, draws) == "possible"
            result[case].append(dict(asdict(hit), same_batch=a.batch == b.batch,
                                     compatibility=review.compatibility(hit, draws)))
        if case == "broken":
            assert any(h["same_batch"] for h in result[case])
            assert any(not h["same_batch"] for h in result[case])
            crown = next(h for h in hits if h.first[0] == "bays#r0/Sill"
                         and any(ref[1].endswith("/crown") for ref in (h.first, h.second)))
            views = {side: review.exposure(crown, eye, [*board, *faces.values()])
                     for side, eye in data["eyes"].items()}
            assert views["straight"].blocker[0] == "screen" and views["oblique"].blocker is None
            result["screened"] = dict(pair=[crown.first, crown.second],
                                      rays={k: asdict(v) for k, v in views.items()})
            print("Screen", views)
            for name in instances:
                # Independent rectangle products. Interiors of the four inlays are disjoint.
                area = 0
                for hit in hits:
                    if hit.first[0] == name + "/Sill":
                        p = hit.patch_um
                        area += abs(sum(a[0]*b[1] - a[1]*b[0] for a, b in zip(p, p[1:] + p[:1]))) / 2
                assert area == (64 + 48 + 32 + 8) * 8 * TICK**2
        else:
            assert not hits, hits[:2]
        print(case, len(instances), "sills", len(faces), "faces", len(hits), "pairs",
              sum(h["same_batch"] for h in result[case]), "within one surface")
    assert data["ready"] == data["restored"] != data["edited"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bake", action="store_true", help="write the standalone game's finish data")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--display", action="store_true")
    args = parser.parse_args()
    path = GAME / "finish.gd"
    if args.bake:
        path.write_bytes(source().encode())
        return
    if not args.out:
        parser.error("supply --out for evidence or --bake to update finish.gd")
    assert path.read_bytes() == source().encode(), "stale finish.gd, run with --bake"
    out = args.out.resolve()
    out.mkdir(parents=True)
    variants = dict(ready=panels(), broken=panels(broken=True), edited=panels(8), restored=panels())
    (out / "request.json").write_text(json.dumps(variants))
    command = [os.environ.get("GODOT", "godot"), "--path", GAME, "--quit-after", "480",
               "--script", "res://review_surfaces.gd"]
    if not args.display:
        command.append("--headless")
    run = subprocess.run([*command, "--", out], text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=60)
    print(run.stdout, end="")
    if run.returncode or "ERROR:" in run.stdout or "PASS sills" not in run.stdout:
        raise RuntimeError("failed to collect workshop surfaces")
    result = inspect(json.loads((out / "faces.json").read_bytes()), variants)
    (out / "findings.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    if args.display:
        for view in ("straight", "oblique"):
            def image(case):
                return (out / f"{case}-{view}.png").read_bytes()
            assert image("ready") == image("restored") != image("edited")
    print("PASS final workshop surfaces")


if __name__ == "__main__":
    main()
