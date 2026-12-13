"""Check the example's cold, warm and edited exports through the Via CLI."""

import argparse
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOL = 1e-8


def point(transform, model):
    return [sum(transform[i + j] * x for j, x in enumerate(model)) + transform[i + 3] for i in (0, 4, 8)]


def check_output(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    (entry,) = [e for e in manifest["exports"].values() if e["output"] == "linear_spans"]
    payload = (folder / entry["folder"] / "spans.json").read_bytes()
    assembly = json.loads(payload)
    assert assembly["format"] == "via.linear-spans/1"
    assert "rail" not in manifest["assets"]
    assert assembly["assets"]["rail"]["files"][0]["path"] == "rail.gltf"
    near = assembly["assets"]["rail"]["mounts"]["near"]
    far = assembly["assets"]["rail"]["mounts"]["far"]
    features = json.loads((folder / "features.json").read_text())["features"]
    names = {f["name"]: f["attrs"] for f in features if f["kind"] == "linear_span"}
    for key, member in assembly["members"].items():
        attrs = names[key]
        assert member["from"] == attrs["start"]["name"] and member["to"] == attrs["end"]["name"]
        a, b = attrs["start"]["at"], attrs["end"]["at"]
        if member["kind"] == "stock":
            assert member["asset"] == "rail"
            t = member["transform"]
            for source, end in ((near, a), (far, b)):
                assert math.dist(point(t, [*source["at"], source["rise"]]), end) < TOL
            for transverse in ([0, 1, 0], [0, 0, 1], [0, 1, 1]):
                assert (
                    abs(math.dist(point(t, transverse), point(t, [0, 0, 0])) - math.hypot(*transverse))
                    < TOL
                )
        else:
            x, m, y = member["points"]
            assert x == a and y == b
            wanted = [(p + q) / 2 for p, q in zip(a, b)]
            wanted[2] -= attrs["sag"]
            assert math.dist(m, wanted) < TOL
    return payload, assembly


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--via", default="via")
    parser.add_argument("--lib", type=Path, default=ROOT / "lib")
    parser.add_argument("--sdk", type=Path, default=ROOT / "sdk/python")
    parser.add_argument(
        "--python", type=Path, help="interpreter with NumPy for the Via SDK", required=True
    )
    args = parser.parse_args()
    world = str(HERE / "world.toml")
    options = ["--lib", str(args.lib.resolve()), "--sdk", str(args.sdk.resolve())]
    with tempfile.TemporaryDirectory(prefix="via-linear-spans-") as work:
        work = Path(work)
        env = {**os.environ, "VIA_CONFIG_DIR": str(work / "config")}

        def via(*parts, success=True):
            got = subprocess.run(
                [args.via, *map(str, parts)],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if success and got.returncode:
                raise SystemExit(got.stderr or got.stdout)
            if not success and got.returncode == 0:
                raise AssertionError("expected infeasible fixed stock to fail")
            return got

        via("config", "program", "python", args.python.absolute())
        via("trust", world, *options, "--yes")

        def build(name, change=None):
            out = work / name
            extra = ["--change", change] if change else []
            via("build", world, *options, "--out", out, "--store", work / "store", *extra)
            via("check", out)
            return check_output(out)

        base_bytes, base = build("base")
        warm_bytes, _ = build("warm")
        assert base_bytes == warm_bytes
        _, raised = build("raised", "raise_b")
        _, sag = build("sag", "resag")
        _, closed = build("closed", "close_opening")
        assert (
            base["gaps"] == raised["gaps"] == ["opening", "upper_opening"]
            and "opening" not in base["members"]
        )
        assert closed["gaps"] == [] and closed["members"].keys() == base["members"].keys() | {
            "opening",
            "upper_opening",
        }
        assert base["assets"] == raised["assets"] == sag["assets"] == closed["assets"]
        for key in base["members"]:
            assert (base["members"][key] != raised["members"][key]) == (
                key in {"rail_ab", "rail_bc", "upper_ab", "upper_bc", "wire_bc"}
            )
            assert (base["members"][key] != sag["members"][key]) == (key == "wire_bc")
            assert base["members"][key] == closed["members"][key]
        parent = HERE / "parent.toml"
        via("trust", parent, *options, "--yes")
        output = work / "imported"
        via("build", parent, *options, "--out", output, "--store", work / "store")
        via("check", output)
        _, joined = check_output(output)
        assert joined["assets"]["rail"]["pack"] == "garden"
        assert joined["gaps"] == ["garden." + name for name in base["gaps"]]
        assert set(joined["members"]) == {"garden." + key for key in base["members"]}
        for key, old in base["members"].items():
            new = joined["members"]["garden." + key]
            assert new["from"] == "garden." + old["from"] and new["to"] == "garden." + old["to"]
            if new["kind"] == "cord":
                before, after = old["points"], new["points"]
            else:
                # Both bearings and an off-axis point exercise the complete imported transform.
                probes = ([0.25, 0, 0.06], [2.75, 0, 0.06], [1, 0.05, 0.12])
                before = [point(old["transform"], p) for p in probes]
                after = [point(new["transform"], p) for p in probes]
            for (x, y, z), actual in zip(before, after, strict=True):
                assert math.dist([16 + y, 32 - x, z + 2], actual) < TOL
        fixed = via(
            "build",
            world,
            *options,
            "--out",
            work / "fixed",
            "--store",
            work / "store",
            "--change",
            "fixed",
            success=False,
        )
        assert "fixed stock 'rail'" in fixed.stderr and "span rail_bc" in fixed.stderr
        assert not (work / "fixed/export/spans/spans.json").exists()
    print(
        "Linear spans passed: source bearings, section, cold/warm bytes, elevation, sag, opening, turned import and refusal."
    )


if __name__ == "__main__":
    main()
