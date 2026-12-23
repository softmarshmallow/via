"""Re-run all three plaque edits with an ordinary Python and two installed Via builds."""

from hashlib import sha256
from importlib.metadata import version
from importlib.util import find_spec
from itertools import permutations
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
ROUTES = ("ordinary", "before", "after")
SCRIPTS = ("studio.py", "enamel.py", "rail/art/ash.png", "rail/art/walnut.png")


def run(python, *args):
    start = perf_counter_ns()
    subprocess.run([python, "-IB", *args], stdout=subprocess.DEVNULL, check=True)
    return (perf_counter_ns() - start) / 1e9


def files(path):
    return {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(path.iterdir()) if f.is_file()}


def installed(python):
    result = subprocess.check_output([python, "-IB", "-c", "import via; print(via.runtime_path())"])
    root = Path(result.decode().strip())
    info = json.loads((root / "via-distribution.json").read_bytes())
    return root / "examples/appearance", info["local"]["fingerprint"]


def main(before, after, root):
    if find_spec("via"):
        raise RuntimeError("Use the separate material environment without Via for this script.")
    root.mkdir()
    plain = sys.executable
    interpreters = {"before": before, "after": after}
    original, first = installed(before)
    current, second = installed(after)
    for name in SCRIPTS:
        if (original / name).read_bytes() != (current / name).read_bytes():
            raise ValueError(f"Changed trial input {name}")
    summary = dict(python=platform.python_version(), numpy=version("numpy"), pillow=version("pillow"),
                   fingerprints=dict(before=first, after=second), edits={})

    def material(python, image, mm, transfer, dest):
        writer = run(python, original / "studio.py", transfer, "--image", image, "--size", "160", "120",
                     "--plate", "100", "60", "--margin", str(mm), "--density", "2")
        reader = run(plain, original / "enamel.py", transfer, dest)
        return [writer, reader]

    # Give the plain edits only the original material, game asset and replacement art.
    source = root / "source"
    art = original / "rail/art"
    material(before, art / "walnut.png", 3, root / "walnut", source)
    (source / "ash.png").write_bytes((art / "ash.png").read_bytes())
    summary["source"] = files(source)

    for edit, margin in (("wood", 3), ("border", 7), ("undo", 3)):
        folder = root / edit
        script = "border.py" if edit == "border" else "ordinary.py"
        # Undo rebuilds the ash revision from the original inputs on all three routes.
        start = root / "wood/0/ordinary" if edit == "border" else source
        records = []
        expected = {}
        # One warm-up, then all six possible orderings. New processes and outputs every time.
        for index, order in enumerate([ROUTES, *permutations(ROUTES)]):
            trial = folder / str(index)
            trial.mkdir(parents=True)
            row = {}
            for route in order:
                game = trial / route
                if route == "ordinary":
                    row[route] = [run(plain, HERE / script, start, game)]
                else:
                    transfer = trial / (route + "-transfer")
                    row[route] = material(interpreters[route], source / "ash.png", margin, transfer, game)
                    data = files(transfer)
                    if len(data) != 8 or data != expected.setdefault("transfer", data):
                        raise ValueError(f"Different transfer at {transfer}")
                data = files(game)
                key = "ordinary" if route == "ordinary" else "appearance"
                if len(data) != 4 or data != expected.setdefault(key, data):
                    raise ValueError(f"Different game files at {game}")
            records.append(row)
            print(edit, index, {k: round(sum(v), 4) for k, v in row.items()}, flush=True)

        if edit != "border" and expected["appearance"] != expected["ordinary"]:
            raise ValueError(f"Different ash material after {edit}")
        if edit == "undo" and expected != summary["edits"]["wood"]["sha256"]:
            raise ValueError("Undo failed")
        stats = {}
        for route in ROUTES:
            samples = [r[route] for r in records[1:]]
            stats[route] = dict(total=median(map(sum, samples)),
                                commands=list(map(median, zip(*samples, strict=True))))
        summary["edits"][edit] = dict(median_seconds=stats, sha256=expected,
                                      warmup_seconds=records[0], runs_seconds=records[1:])
        (root / "timings.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(edit, stats, flush=True)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
