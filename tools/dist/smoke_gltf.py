"""Check the installed glTF and OpenUSD exporters against native builds and a separate source run."""

import json
from pathlib import Path
import runpy
import shutil
import tomllib

ROOT = Path(__file__).resolve().parents[2]
EXPORTER = Path("engines/gltf/export.py")
USD_EXPORTER = Path("engines/usd/export.py")


def installed_exporter(bundle, script=EXPORTER):
    path = bundle / script
    if not path.is_file() or path.resolve() != path:
        raise ValueError(f"Missing or external installed exporter: {path}")
    return path


def fixture(work, name, inputs):
    """Only copy the public world and its pack. Never copy stores or local workers."""
    source, target = ROOT / "examples" / name, work / name
    for item in inputs:
        path = target / item
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / item, path)
    return target


def stage_files(path):
    """An OpenUSD stage: its file, and those of the folder beside it."""
    parts = path.with_name(path.name + ".parts")
    return {p.relative_to(path.parent).as_posix(): p.read_bytes()
            for p in (path, *sorted(parts.rglob("*"))) if p.is_file()}


def verify_exports(bundle, python, via, work, run, build, base, moved):
    exporter, usd_exporter = installed_exporter(bundle), installed_exporter(bundle, USD_EXPORTER)
    # These are output inspectors in the test process. Neither exports a scene.
    glb = runpy.run_path(str(ROOT / "tools/conformance/via_conformance/gltf_check.py"))
    spans = runpy.run_path(str(ROOT / "engines/gltf/test_linear_spans.py"))["LinearSpanTests"]()

    def compare(folder, count, *, pack=None, label=None, span_prefix=None):
        label = label or folder.name
        out = work / f"{label}.glb"
        args = ["--pack", pack] if pack else []
        summary = json.loads(run(python, "-ISB", exporter, folder, "--out", out, *args))
        manifest = json.loads((folder / "manifest.json").read_bytes())
        faults = []
        doc, binary = glb["read_glb"](out, faults)
        if doc is not None:
            glb["check"](doc, binary, faults)
        if faults:
            raise ValueError(f"{label}: {faults}")
        nodes = doc["nodes"]
        root, = doc["scenes"][doc["scene"]]["nodes"]
        meta = nodes[root]["extras"]["via"]
        if nodes[root]["name"] != manifest["world"] or any(
                meta[k] != manifest[k] for k in ("id", "format", "frame", "seed")):
            raise ValueError(f"{label}: wrong Via root or build identity")
        # Linear assembly members also carry instance IDs but are not placements.
        instances = [node.get("extras", {}).get("via", {}) for node in nodes]
        placed = [m["instance"] for m in instances if "instance" in m and "from" not in m]
        names = (folder / manifest["instances"]["names"]).read_text("utf-8").splitlines()
        if not (len(placed) == manifest["instances"]["count"] == count and sorted(placed) == sorted(names)):
            raise ValueError(f"{label}: wrong placement count or identities")
        expected = {"bytes": out.stat().st_size, "instances": count,
                    "nodes": len(nodes), "meshes": len(doc["meshes"])}
        if summary != expected:
            raise ValueError(f"{label}: expected {expected}, got {summary}")
        if span_prefix is not None:
            spans.check_scene(folder, doc, [binary], span_prefix)

        # The control cannot supply a missing export. Use the same checked build,
        # a fresh process, no site packages and a different output file.
        control = work / f"{label}.source.glb"
        reference = run(python, "-ISB", ROOT / EXPORTER, folder, "--out", control, *args)
        if summary != json.loads(reference) or out.read_bytes() != control.read_bytes():
            raise ValueError(f"{label}: installed and source exports differ")
        print(f"GLB {label}: {count} placements, {summary['bytes']} bytes match source", flush=True)
        return out.read_bytes(), compare_usd(folder, label, count, args)

    def compare_usd(folder, label, count, args):
        """The same build as an OpenUSD stage. The exporter's own tests read what a stage holds."""
        # The first file names the folder beside it, so exports to compare have one name.
        out, control = work / f"{label} usd/world.usdc", work / f"{label} source usd/world.usdc"
        out.parent.mkdir()
        control.parent.mkdir()
        summary, reference = (json.loads(run(python, "-ISB", script, folder, "--out", path, *args))
                              for script, path in ((usd_exporter, out), (ROOT / USD_EXPORTER, control)))
        files = stage_files(out)
        size = sum(map(len, files.values()))
        if (not files[out.name].startswith(b"PXR-USDC") or len(files) == 1
                or (summary["bytes"], summary["instances"]) != (size, count)):
            raise ValueError(f"{label}: wrong OpenUSD stage: {summary}")
        if summary != reference or files != stage_files(control):
            raise ValueError(f"{label}: installed and source OpenUSD exports differ")
        print(f"USD {label}: {count} placements, {size} bytes in {len(files)} files match source", flush=True)
        return files

    for script in (exporter, usd_exporter):
        run(python, "-ISB", script, base, expect=2)
    compare(base, 148)
    compare(moved, 144)

    # Trust only these reviewed fixtures in the temporary profile. Their workers
    # resolve through lib:building and lib:town in the installation.
    court = fixture(work, "court", ["world.toml", "walls.toml", "packs/timber.toml",
                                    "packs/timber.facts.toml"])
    timber = court / "packs/timber"
    timber.mkdir()
    kit = tomllib.loads((court / "packs/timber.toml").read_text("utf-8"))
    for asset in kit["asset"].values():
        name = asset["file"]
        shutil.copyfile(ROOT / "examples/court/packs/timber" / name, timber / name)
    run(via, "trust", court / "world.toml", "--yes")
    halls = work / "halls"
    build(court / "world.toml", halls)
    inferred = compare(halls, 311)
    relocated = timber.rename(work / "relocated timber")
    for script, name in ((exporter, "missing.glb"), (usd_exporter, "missing.usdc")):
        missing = work / name
        error = run(python, "-ISB", script, halls, "--out", missing, expect=1)
        if (not error.startswith("export.py:") or "timber" not in error or ".glb" not in error
                or any(work.glob("missing.*"))):
            raise ValueError(f"Expected refusal for missing timber models: {error}")
    explicit = compare(halls, 311, pack=relocated, label="relocated")
    for form, before, after in zip(("GLB", "OpenUSD stage"), inferred, explicit):
        if before != after:
            raise ValueError(f"Moving the timber pack changed the {form}")

    garden = fixture(work, "linear-spans", ["world.toml", "parent.toml", "pack.toml", "rail.gltf"])
    world = garden / "world.toml"
    run(via, "trust", world, "--yes")
    build(world, work / "rails")
    build(world, work / "raised", "--change", "raise_b")
    original = json.loads((work / "rails/manifest.json").read_bytes())
    raised = json.loads((work / "raised/manifest.json").read_bytes())
    if "high_post" in original["assets"] or "high_post" not in raised["assets"]:
        raise ValueError("The raise_b edit did not replace the original post")
    compare(work / "rails", 4, span_prefix="")
    compare(work / "raised", 4, span_prefix="")
    parent = garden / "parent.toml"
    run(via, "trust", parent, "--yes")
    build(parent, work / "imported")
    # An unrelated top-level override must not displace the imported pack.
    compare(work / "imported", 4, pack=relocated, span_prefix="garden.")
