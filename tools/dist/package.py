"""Assemble a portable Via distribution from tested binaries and pinned runtime inputs."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
PYTHON = "3.12.16"
BUILD = "20261211"
UPSTREAM = "https://github.com/astral-sh/python-build-standalone"
NOTICES = "edefda057867264524659d0d57e0e2870a865836d03eebfb5e8dbadb960bf242"

# Interpreter target, NumPy wheel platform, SHA256SUMS entry for install_only_stripped.
TARGETS = {
    ("macos", "aarch64"): ("apple-darwin", "macosx_11_0_arm64",
                            "3bd0bed8be496ce15ab7cd4e6d0426a43d72c238c3e101a618f078b8204ce937"),
    ("macos", "x86_64"): ("apple-darwin", "macosx_10_13_x86_64",
                           "d09ad35535460dab4e0138ff7773c6d28694efa012898b5ae82d278e9d6f157d"),
    ("linux", "aarch64"): ("unknown-linux-gnu", "manylinux_2_27_aarch64.manylinux_2_28_aarch64",
                            "f6ef16a71467610f47734e0621aaf4e7d3ea14e8000ca62999e43a02e25065a0"),
    ("linux", "x86_64"): ("unknown-linux-gnu", "manylinux_2_27_x86_64.manylinux_2_28_x86_64",
                           "cd332a11067f6b347839bc5f88a350b0bc00437a1e1db7629d66e03a7d4fba56"),
    ("windows", "aarch64"): ("pc-windows-msvc", "win_arm64",
                              "57f85c827b81a001f5ee2776d1f828b025003e9f80f2949f5def18d3da8b1e00"),
    ("windows", "x86_64"): ("pc-windows-msvc", "win_amd64",
                             "7e10570ab4d0c7b21560f86ddf8b2214f4192a9ec4428c57b8250adab68755cd"),
}
ARCH = {"aarch64": "arm64", "x86_64": "x64"}


def workspace_version():
    return tomllib.loads((ROOT / "Cargo.toml").read_text("utf-8"))["workspace"]["package"]["version"]


def archive_name(version, os_name, arch):
    suffix = ".zip" if os_name == "windows" else ".tar.gz"
    return f"via-v{version}-{os_name}-{ARCH[arch]}{suffix}"


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, encoding="utf-8").strip()


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(folder, name, url, digest):
    path = folder / name
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            temp = Path(tmp) / name
            subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                            "--proto", "=https", "--retry", "3", "--max-time", "240",
                            "--output", temp, url], check=True)
            if sha256(temp) != digest:
                raise ValueError(f"Unexpected SHA-256 for {url}")
            temp.replace(path)
    elif sha256(path) != digest:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return path


def numpy_wheel(platform):
    lock = tomllib.loads((ROOT / "sdk/python/uv.lock").read_text("utf-8"))
    # A lock refresh must still select exactly one wheel on the CI interpreter.
    suffix = f"-cp312-cp312-{platform}.whl"
    matches = []
    for pkg in lock["package"]:
        if pkg["name"] != "numpy":
            continue
        markers = pkg.get("resolution-markers", [])
        if markers and "python_full_version >= '3.12'" not in markers:
            continue
        matches.extend((pkg["version"], w) for w in pkg["wheels"] if w["url"].endswith(suffix))
    if len(matches) != 1:
        raise ValueError(f"Expected a unique locked NumPy wheel ending in {suffix}")
    return matches[0]


def runtime_member(member):
    # Don't ship packaging tools, build-machine launchers or the case-sensitive
    # terminfo alias tree, whose links can form cycles on case-folding volumes.
    path = Path(member.name)
    if not path.parts or path.parts[0] != "python" or ".." in path.parts:
        raise ValueError(f"Unexpected interpreter member {member.name}")
    if "site-packages" in path.parts or "__pycache__" in path.parts:
        return False
    if len(path.parts) > 1 and path.parts[1] in {"Scripts", "include", "libs", "share"}:
        return False
    if member.name.startswith("python/bin/"):
        return path.name in {"python", "python3", "python3.12"}
    return not member.name.startswith("python/lib/pkgconfig/")


def install_runtime(root, cache, os_name, arch):
    target, platform, digest = TARGETS[os_name, arch]
    archive = f"cpython-{PYTHON}+{BUILD}-{arch}-{target}-install_only_stripped.tar.gz"
    source = fetch(cache, archive, f"{UPSTREAM}/releases/download/{BUILD}/{archive}", digest)
    version, wheel = numpy_wheel(platform)
    wheel_hash = wheel["hash"].removeprefix("sha256:")
    numpy = fetch(cache, wheel["url"].split("/")[-1], wheel["url"], wheel_hash)
    runtime = root / "runtime"
    with tarfile.open(source, "r:gz") as bundle:
        bundle.extractall(runtime, members=filter(runtime_member, bundle), filter="data")
    python = runtime / "python"
    site = python / ("Lib" if os_name == "windows" else "lib/python3.12") / "site-packages"
    executable = python / ("python.exe" if os_name == "windows" else "bin/python3.12")
    if not executable.is_file():
        raise ValueError(f"Missing interpreter {executable}")
    with zipfile.ZipFile(numpy) as whl:
        allowed = {"numpy", "numpy.libs", f"numpy-{version}.dist-info"}
        for name in whl.namelist():
            if name.split("/")[0] not in allowed or ".." in name.split("/") or "\\" in name:
                raise ValueError(f"Unexpected wheel member {name}")
        whl.extractall(site)
    if not (site / f"numpy-{version}.dist-info/licenses/LICENSE.txt").is_file():
        raise ValueError("Missing NumPy notices")
    return {"python": PYTHON, "numpy": version, "python_build": BUILD,
            "python_sha256": digest, "numpy_sha256": wheel_hash}


def notices(root, cache, target):
    # The small CPython archives omit the standalone project's dependency license folder.
    licenses = root / "notices"
    licenses.mkdir()
    url = f"https://codeload.github.com/astral-sh/python-build-standalone/tar.gz/refs/tags/{BUILD}"
    with tarfile.open(fetch(cache, "python-notices.tar.gz", url, NOTICES)) as src:
        for member in src:
            if member.isfile() and member.name.startswith(f"python-build-standalone-{BUILD}/LICENSE"):
                (licenses / Path(member.name).name).write_bytes(src.extractfile(member).read())
    if not (licenses / "LICENSE.cpython.txt").is_file():
        raise ValueError("Missing Python distribution notices")
    rust_notices(root, target, [
        f"Python {PYTHON} from {UPSTREAM}/releases/tag/{BUILD}.",
        "See notices/LICENSE* for the upstream license collection and runtime/python for CPython.",
        "NumPy and its native dependency notices are under site-packages/numpy-*.dist-info/licenses.",
    ])


def rust_notices(root, target, preamble=(), *, wheel=False):
    licenses = root / "notices"
    licenses.mkdir(exist_ok=True)
    rust = Path(command("rustc", "--print", "sysroot")) / "share/doc/rust"
    shutil.copy2(rust / "COPYRIGHT-library.html", licenses)
    shutil.copytree(rust / "licenses", licenses / "licenses")
    args = ["--locked", "--offline"]
    tree = command("cargo", "tree", *args, "--target", target, "-p", "via-cli", "-p", "via-terrain",
                   *(["-p", "via-craft"] if wheel else []), "--prefix", "none", "--edges", "normal,build")
    used = {tuple(line.split()[:2]) for line in tree.splitlines()}
    metadata = json.loads(command("cargo", "metadata", *args, "--format-version", "1",
                                  "--filter-platform", target))
    lines = [*preamble,
        "See notices/COPYRIGHT-library.html for the Rust standard library.",
        "", "Rust dependencies", "",
    ]
    for pkg in metadata["packages"]:
        if not pkg["source"] or (pkg["name"], "v" + pkg["version"]) not in used:
            continue
        key = f'{pkg["name"]}-{pkg["version"]}'
        source = Path(pkg["manifest_path"]).parent
        files = [p for p in source.iterdir() if p.is_file() and
                 p.name.lower().startswith(("license", "copying", "notice", "copyright"))]
        if not files:
            raise ValueError(f"Review missing license for {key}")
        dest = licenses / "crates" / key
        dest.mkdir(parents=True)
        for path in files:
            shutil.copy2(path, dest)
        lines.append(f'{key} ({pkg["license"]})  notices/crates/{key}/')
    (root / "THIRD_PARTY_NOTICES").write_text("\n".join(lines) + "\n", encoding="utf-8")


ARCHIVE_PROGRAMS = ("via", "via-terrain")
WHEEL_PROGRAMS = (*ARCHIVE_PROGRAMS, "via-craft")


# An explicit list excludes local stores, SDK environments, credentials and fetched models.
RUNTIME_PATHS = ("LICENSE", "ASSETS.md", "lib", "tools/caverns/author.py", "tools/packgen/packgen.py",
                 "examples/ford", "engines/godot/addons/via_loader", "engines/gltf/export.py", "engines/usd/export.py")
# Editable drawings accompany the Python package only. Git's explicit glob
# mode keeps '*' inside one directory, excluding generated and nested files.
CRAFT_FILES = ("examples/craft/*.py", "examples/craft/finishes/*.png", "examples/craft/counter.toml",
               "examples/craft/USAGE.md", "examples/craft/viewer/project.godot",
               "examples/craft/viewer/capture.gd", "examples/craft/viewer/preview.gd")
APPEARANCE_FILES = tuple("examples/appearance/" + name for name in (
    "USAGE.md", "TRIAL.md", "studio.py", "enamel.py", "rail/ASSETS.md",
    "rail/rail.py", "rail/model.py", "rail/replace_rail.py", "rail/versions.py",
    "rail/art/ash.png", "rail/art/ash-end.png", "rail/art/walnut.png", "rail/art/walnut-end.png",
    "rail/art/deep.png", "rail/art/shallow.png", "rail/art/alternate-deep.png",
    "rail/art/alternate-shallow.png", "landing/landing.py", "landing/art.py",
    "landing/steps/row.py", "landing/steps/fixed.py",
))
WHEEL_PATHS = RUNTIME_PATHS + tuple(":(glob)" + pattern for pattern in CRAFT_FILES) + APPEARANCE_FILES


def craft_input(name):
    path = PurePosixPath("/") / name
    return any(path.match("/" + pattern) for pattern in CRAFT_FILES)


def wheel_input(name):
    return name in APPEARANCE_FILES or craft_input(name)


def runtime_inputs(extra=(), *, wheel=False):
    paths = WHEEL_PATHS if wheel else RUNTIME_PATHS
    tracked = command("git", "ls-files", "-z", "--", *paths).split("\0")
    for item in (*tracked, *extra):
        if not item or item == "examples/ford/README.md":
            continue
        src = ROOT / item
        if not src.is_file() or src.resolve() != src:
            raise ValueError(f"Expected a regular file at {item}")
        yield item.replace("engines/godot/", "integrations/godot/"), src


def copy_inputs(root, release, windows, extra=(), *, wheel=False):
    for name, src in runtime_inputs(extra, wheel=wheel):
        dest = root / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dest)
    binary = root / "bin"
    binary.mkdir()
    for prog in WHEEL_PROGRAMS if wheel else ARCHIVE_PROGRAMS:
        file = prog + (".exe" if windows else "")
        shutil.copy2(release / file, binary / file)


def portable_launchers(root, windows):
    shutil.copyfile(ROOT / "tools/dist/README.md", root / "README.md")
    binary = root / "bin"
    if windows:
        launcher = binary / "via-cavern.cmd"
        launcher.write_text(
            '@echo off\nsetlocal DisableDelayedExpansion\nset "base=%~dp0.."\n'
            '"%base%\\runtime\\python\\python.exe" -IB "%base%\\tools\\caverns\\author.py" '
            '--via "%base%\\bin\\via.exe" --lib "%base%\\lib" %*\n', newline="\r\n", encoding="ascii")
    else:
        launcher = binary / "via-cavern"
        launcher.write_text(
            '#!/bin/sh\nset -eu\nbase=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)\n'
            'exec "$base/runtime/python/bin/python3.12" -IB "$base/tools/caverns/author.py" '
            '--via "$base/bin/via" --lib "$base/lib" "$@"\n', encoding="ascii")
        launcher.chmod(0o755)


def package(os_name, arch, out, cache):
    target = f"{arch}-{TARGETS[os_name, arch][0]}"
    if f"host: {target}" not in command("rustc", "-vV").splitlines():
        raise ValueError(f"Build the distribution on a native {target} runner")
    version = workspace_version()
    archive = out / archive_name(version, os_name, arch)
    release = Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "target")) / "release"
    out.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        root = Path(tmp) / archive.name.removesuffix(".tar.gz").removesuffix(".zip")
        copy_inputs(root, release, os_name == "windows")
        portable_launchers(root, os_name == "windows")
        manifest = {"format": "via-distribution-1", "version": version,
                    "os": os_name, "arch": ARCH[arch], "commit": command("git", "rev-parse", "HEAD")}
        manifest.update(install_runtime(root, cache, os_name, arch))
        notices(root, cache, target)
        marker = json.dumps(manifest, indent=2, sort_keys=True)
        (root / "via-distribution.json").write_text(marker + "\n", encoding="utf-8")
        fmt = "zip" if os_name == "windows" else "gztar"
        path = shutil.make_archive(str(root), fmt, root_dir=tmp, base_dir=root.name,
                                   owner="root", group="root")
        Path(path).replace(archive)
    print(sha256(archive), archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--os", required=True, choices=["linux", "windows", "macos"])
    parser.add_argument("--arch", required=True, choices=ARCH)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cache", type=Path, help="reuse verified upstream downloads")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        package(options.os, options.arch, options.out, options.cache or Path(scratch))
