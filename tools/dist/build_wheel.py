"""Assemble and verify libvia wheels from native Via builds."""

import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import package


SDK = package.ROOT / "sdk/python"
PLATFORMS = {
    ("macos", "aarch64"): "macosx_11_0_arm64",
    ("macos", "x86_64"): "macosx_11_0_x86_64",
    ("linux", "aarch64"): "manylinux_2_28_aarch64",
    ("linux", "x86_64"): "manylinux_2_28_x86_64",
    ("windows", "aarch64"): "win_arm64",
    ("windows", "x86_64"): "win_amd64",
}


def verify_inputs(wheel, inputs):
    """Check the actual payload, including files a wheel builder might filter out."""
    names = wheel.namelist()
    entries = set(names)
    if len(names) != len(entries):
        raise ValueError(f"Duplicate entries in {wheel.filename}")
    for name in entries - inputs.keys():
        if name.startswith(("via/_runtime/examples/craft/", "via/_runtime/examples/appearance/")):
            raise ValueError(f"Unexpected {name} in {wheel.filename}")
    for name, source in inputs.items():
        if name not in entries or wheel.read(name) != source.read_bytes():
            raise ValueError(f"Missing or modified {name} in {wheel.filename}")


def verify(folder, version, commit, targets, *, sdk_extra=(), runtime_extra=(), local=None):
    expected = {f"libvia-{version}-py3-none-{PLATFORMS[k]}.whl": k for k in targets}
    if {p.name for p in folder.iterdir() if not p.name.startswith(".")} != expected.keys():
        raise ValueError(f"Expected exactly {sorted(expected)} in {folder}")
    root = "via/_runtime/"
    inputs = {root + name: src for name, src in package.runtime_inputs(runtime_extra, wheel=True)}
    tracked = package.command("git", "ls-files", "-z", "--", "sdk/python/via", "sdk/python/viasdk")
    for item in (*tracked.split("\0"), *sdk_extra):
        if item:
            inputs[item.removeprefix("sdk/python/")] = package.ROOT / item
    for filename, (system, arch) in expected.items():
        with zipfile.ZipFile(folder / filename) as wheel:
            verify_inputs(wheel, inputs)
            marker = json.loads(wheel.read(root + "via-distribution.json"))
            if marker != manifest(system, arch, commit, local):
                raise ValueError(f"Wrong native payload in {filename}: {marker}")
            metadata = wheel.read(f"libvia-{version}.dist-info/WHEEL").decode().splitlines()
            if ("Root-Is-Purelib: false" not in metadata or
                    f"Tag: py3-none-{marker['platform']}" not in metadata):
                raise ValueError(f"Incorrect wheel tag in {filename}")
            for exe in package.WHEEL_PROGRAMS:
                info = wheel.getinfo(root + "bin/" + exe + (".exe" if system == "windows" else ""))
                if not info.file_size or (system != "windows" and not (info.external_attr >> 16) & 0o111):
                    raise ValueError(f"Expected executable {exe} in {filename}")
            wheel.getinfo("via/craft/__init__.py")
            for name in package.APPEARANCE_FILES:
                wheel.getinfo(root + name)
            for name in ("LICENSE", "ASSETS.md", "THIRD_PARTY_NOTICES", "notices/COPYRIGHT-library.html",
                         "examples/craft/USAGE.md", "examples/craft/viewer/project.godot",
                         "lib/packs/primitive.toml", "examples/ford/world.toml", "tools/caverns/author.py",
                         "tools/packgen/packgen.py", "integrations/godot/addons/via_loader/loader.gd",
                         "engines/gltf/export.py", "engines/usd/export.py"):
                wheel.getinfo(root + name)
            if any(n.startswith(root + "runtime/") for n in wheel.namelist()):
                raise ValueError("Unexpected interpreter in wheel")
            print(package.sha256(folder / filename), filename)


def manifest(system, arch, commit, local=None):
    return {**({"local": local} if local else {}), "format": "via-distribution-1", "runtime": "wheel",
            "version": package.workspace_version(), "commit": commit,
            "os": system, "arch": package.ARCH[arch], "platform": PLATFORMS[system, arch]}


def build(folder, version, commit, *, sdk_extra=(), runtime_extra=(), local=None):
    rust = package.command("rustc", "-vV").splitlines()
    target = next(line.removeprefix("host: ") for line in rust if line.startswith("host: "))
    system, arch = next(k for k, v in package.TARGETS.items() if target == f"{k[1]}-{v[0]}")
    release = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release"
    if system == "linux":
        hashes = "".join(f"{package.sha256(release / exe)}  {exe}\n" for exe in package.WHEEL_PROGRAMS)
        certificate = release / ".via-manylinux-verified"
        if not certificate.is_file() or certificate.read_text() != hashes:
            raise ValueError("Run tools/dist/build_manylinux.sh before building Linux wheels")
    if system == "macos":
        for exe in package.WHEEL_PROGRAMS:
            binary = str(release / exe)
            floor = re.search(r"minos (\d+)\.(\d+)", package.command("otool", "-l", binary))
            if (not floor or tuple(map(int, floor.groups())) > (11, 0) or
                    package.command("lipo", "-archs", binary) != PLATFORMS[system, arch].removeprefix("macosx_11_0_")):
                raise ValueError(f"Incompatible macOS build: {binary}")
    if (SDK / "LICENSE").read_bytes() != (package.ROOT / "LICENSE").read_bytes():
        raise ValueError("SDK license differs from Via's license")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "src"
        tracked = package.command("git", "ls-files", "-z", "--", "sdk/python")
        for name in (*tracked.split("\0"), *sdk_extra):
            if not name:
                continue
            original = package.ROOT / name
            if not original.is_file() or original.resolve() != original:
                raise ValueError(f"Expected regular file at {name}")
            dest = source / original.relative_to(SDK)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, dest)
        root = source / "via/_runtime"
        package.copy_inputs(root, release, system == "windows", runtime_extra, wheel=True)
        package.rust_notices(root, target, wheel=True)
        (root / "via-distribution.json").write_text(
            json.dumps(manifest(system, arch, commit, local), sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
        subprocess.run(["uv", "build", "--python", sys.executable, "--wheel", "--out-dir",
                        folder, source], check=True)
    verify(folder, version, commit, [(system, arch)], sdk_extra=sdk_extra,
           runtime_extra=runtime_extra, local=local)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--check-all", action="store_true", help="verify the complete six-wheel set")
    args = parser.parse_args()
    sha = package.command("git", "rev-parse", "HEAD")
    sys.path.insert(0, str(SDK))
    from via import __version__

    if args.check_all:
        verify(args.out, __version__, sha, PLATFORMS)
    else:
        build(args.out.resolve(), __version__, sha)
