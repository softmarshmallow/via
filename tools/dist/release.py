"""Check manual CI artifacts and assemble the exact archives that passed smoke tests."""

import argparse
import json
import re
import shutil
import tarfile
import zipfile
from pathlib import Path

import package


def artifacts(root, prefix, names):
    """Keep downloads separate so two runner uploads cannot silently overwrite each other."""
    expected = {f"{prefix}-{os}-{arch}" for os, arch in package.TARGETS}
    actual = {entry.name for entry in root.iterdir()}
    if actual != expected:
        raise ValueError(f"{root}: missing {sorted(expected - actual)}, extra {sorted(actual - expected)}")
    for os, arch in sorted(package.TARGETS):
        folder = root / f"{prefix}-{os}-{arch}"
        path = folder / names(os, arch)
        if list(folder.iterdir()) != [path] or path.is_symlink() or not path.is_file():
            raise ValueError(f"{folder}: expected only {path.name}")
        yield os, arch, path


def check_records(root):
    # The general 'compare' command permits different case selections. CI runs the entire suite.
    cases = None
    for os, arch, path in artifacts(root, "record", lambda o, a: f"{o}-{a}.json"):
        record = json.loads(path.read_bytes())
        if record.get("system") != {"os": os, "arch": arch} or record.get("milestone") != 7:
            raise ValueError(f"{path}: wrong platform or milestone")
        selected = record.get("cases")
        if not isinstance(selected, dict) or not selected:
            raise ValueError(f"{path}: empty case selection")
        if cases is not None and set(selected) != cases:
            raise ValueError(f"{path}: missing or mismatched case selection")
        cases = set(selected)


def metadata(path):
    name = path.name.removesuffix(".tar.gz").removesuffix(".zip") + "/via-distribution.json"
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            return json.loads(archive.read(name))
    with tarfile.open(path, "r:gz") as archive:
        member = archive.getmember(name)
        if not member.isfile():
            raise ValueError(f"{path}: expected a regular metadata file")
        with archive.extractfile(member) as stream:
            return json.load(stream)


def assemble(root, out, commit):
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Expected the full Git commit SHA")
    version = package.workspace_version()
    identity = {"version": version, "commit": commit}
    archives = []
    for os, arch, path in artifacts(root, "archive", lambda o, a: package.archive_name(version, o, a)):
        marker = metadata(path)
        _, platform, python_hash = package.TARGETS[os, arch]
        numpy, wheel = package.numpy_wheel(platform)
        expected = {
            **identity, "format": "via-distribution-1", "os": os, "arch": package.ARCH[arch],
            "python": package.PYTHON, "python_build": package.BUILD, "python_sha256": python_hash,
            "numpy": numpy, "numpy_sha256": wheel["hash"].removeprefix("sha256:"),
        }
        for key, value in expected.items():
            if marker.get(key) != value:
                raise ValueError(f"{path}: expected {key} {value}")
        archives.append((path, marker))

    out.mkdir()
    files = []
    sums = {}
    for path, marker in archives:
        dest = out / path.name
        shutil.copyfile(path, dest)
        sums[path.name] = package.sha256(dest)
        files.append({
            "name": path.name, "os": marker["os"], "arch": marker["arch"],
            "python": marker["python"], "numpy": marker["numpy"],
            "bytes": dest.stat().st_size, "sha256": sums[path.name],
        })
    manifest = {"format": "via-release-1", **identity, "archives": files}
    info = out / "release.json"
    info.write_bytes((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    sums[info.name] = package.sha256(info)
    checks = "".join(f"{sums[name]}  {name}\n" for name in sorted(sums))
    (out / "SHA256SUMS").write_bytes(checks.encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check-records").add_argument("records", type=Path)
    build = sub.add_parser("assemble")
    build.add_argument("archives", type=Path)
    build.add_argument("out", type=Path)
    build.add_argument("--commit", required=True)
    args = parser.parse_args()
    if args.command == "check-records":
        check_records(args.records)
    else:
        assemble(args.archives, args.out, args.commit)


if __name__ == "__main__":
    main()
