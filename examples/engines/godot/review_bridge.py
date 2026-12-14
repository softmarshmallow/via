"""Run with the candidate wheel after prepare.py. Measure the final bound Godot scene."""

from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import tempfile

import via


def measure(game, output, args):
    result = subprocess.run([os.environ.get("GODOT", "godot"), "--headless", "--path", game,
                             "--script", "res://review.gd", "--quit-after", "120",
                             "--", output, "--walk", *args], capture_output=True, text=True, timeout=30)
    if result.returncode or "ERROR:" in result.stderr or not output.is_file():
        raise RuntimeError(result.stdout + result.stderr)
    data = json.loads(output.read_bytes())
    review = via.library("review.geometry")
    bracket = review.Part(data["id"], data["visual"], data["collider"])
    deck = review.Support("bridge.deck", data["deck"])
    player = review.Envelope(350, 1800, 1200, 1)
    start, end = data["route"]
    zone = review.Reservation("crossing", deck.id, start, end, 350, 0, 1800, ("solid",))
    overlaps = review.conflicts(zone, [bracket], [deck], (1, 0))
    assert [hit.part for hit in overlaps] == (["bracket"] if args else [])
    # The named deck and ground below it are separate measurements.
    contact = via.library("land.contact")
    x, y, z = data["middle"]
    probe = contact.ContactSample((x, y), ((z, z + 1800),))
    report = contact.audit_contact(lambda points: [data["ground"] for _ in points],
                                   clearance=[contact.ClearanceZone("crossing", (probe,), 300)])
    assert report.passed, report
    targets = [(*end[:2], end[2] + height) for height in (1300, 1700)]
    view = review.sightlines(data["eye"], targets, [bracket])
    assert view.occluders == (("bracket", None) if args else (None, None)), view
    print("Reserved area", overlaps, "visible", view.visible)
    for route in (data["route"], data["route"][::-1]):
        hit = review.clearance(route, player, [bracket], [deck])
        if args:
            assert hit and hit.part == "bracket" and hit.reason == "headroom", hit
            assert hit.deficit_mm == 500 and hit.distance_mm == 9800, hit
            assert hit.source == ("visual" if "--visual-only" in args else "collider"), hit
        else:
            assert hit is None, hit
        print(args, asdict(hit) if hit else "clear")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        for i, args in enumerate((["--obstruction"], ["--visual-only"], [])):
            measure(Path(__file__).parent / "game", Path(scratch) / f"faces-{i}.json", args)
