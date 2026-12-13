"""Run the coast cave's triangle collision checks with headless Godot 4."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

REPORT_PREFIX = "COAST_COLLISION_REPORT "


def run_godot(godot, project, mesh, variant):
    try:
        mesh = mesh.resolve(strict=True)
        result = subprocess.run(
            [
                godot,
                "--headless",
                "--log-file",
                str(project / "godot.log"),
                "--path",
                str(project),
                "--script",
                str(Path(__file__).with_name("collision_qa.gd").resolve()),
                "--",
                str(mesh),
                variant,
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SystemExit(f"Cannot run Godot collision QA: {error}") from error

    for line in result.stdout.splitlines():
        if line.startswith(REPORT_PREFIX):
            report = json.loads(line.removeprefix(REPORT_PREFIX))
            if result.returncode not in (0, 1):
                break
            if bool(result.returncode) == report["passed"]:
                break
            report["mesh_exchange_sha256"] = hashlib.sha256(
                mesh.read_bytes()
            ).hexdigest()
            return report
    raise SystemExit(
        f"Godot collision QA did not return a report:\n{result.stdout}{result.stderr}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "with_ramp", type=Path, help="triangle exchange JSON for the full cave"
    )
    parser.add_argument(
        "without_ramp", type=Path, help="triangle exchange JSON for the ramp edit"
    )
    parser.add_argument(
        "--low-roof", type=Path, help="triangle exchange JSON for the roof edit"
    )
    parser.add_argument("--godot", default=os.environ.get("GODOT", "godot"))
    parser.add_argument(
        "--report", type=Path, help="write the JSON result to this path"
    )
    args = parser.parse_args()

    variants = {"with_ramp": args.with_ramp, "without_ramp": args.without_ramp}
    if args.low_roof is not None:
        variants["low_roof"] = args.low_roof
    with tempfile.TemporaryDirectory(prefix="via-coast-qa-") as temp:
        project = Path(temp)
        (project / "project.godot").write_text(
            'config_version=5\n\n[application]\nconfig/name="Via coast collision QA"\n'
            '\n[physics]\n3d/physics_engine="GodotPhysics3D"\n',
            encoding="utf-8",
        )
        reports = {
            name: run_godot(args.godot, project, mesh, name)
            for name, mesh in variants.items()
        }

    summary = {
        "passed": all(report["passed"] for report in reports.values()),
        "variants": reports,
    }
    content = json.dumps(summary, indent=2) + "\n"
    if args.report is not None:
        args.report.write_text(content, encoding="utf-8")
        for name, report in reports.items():
            errors = ", ".join(report["failures"])
            print(f"{name}: {'FAIL ' + errors if errors else 'PASS'}")
    else:
        print(content, end="")
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
