"""Build or select an isolated libvia installation. See docs/distribution.md."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import build_wheel
import package

PIN = "1.0.0a3"
ROOT = package.ROOT
SDK = ("sdk/python/via", "sdk/python/viasdk")
EXE = ".exe" if os.name == "nt" else ""
MARKER = "via/_runtime/via-distribution.json"
SUFFIXES = {".py", ".toml", ".glb", ".png", ".gd", ".gdshader", ".gdshaderinc", ".cfg", ".md", ".uid"}


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def select(new, requested):
    for name in requested:
        p = Path(name)
        regular = (name.startswith(tuple(root + "/" for root in (*SDK, *package.RUNTIME_PATHS)))
                   and p.suffix in SUFFIXES and (not name.startswith("sdk/") or p.suffix == ".py"))
        if (name not in new or p.is_absolute() or p.as_posix() != name
                or any(part.startswith(".") for part in p.parts)
                or not (regular or package.wheel_input(name))):
            raise ValueError(f"Ineligible new file {name}. Select only reviewed new SDK or runtime files.")
    omitted = sorted(new.difference(requested))
    if omitted:
        raise ValueError("Review unselected files, move them out or add " +
                         " ".join(f"--include {p}" for p in omitted))
    return sorted(new)


def check_listed(new):
    """Appearance drawings ship by name. A new one beside them would silently stay behind."""
    folders = {Path(name).parent for name in package.APPEARANCE_FILES}
    missing = sorted(name for name in new if Path(name).parent in folders
                     and Path(name).suffix in SUFFIXES and not Path(name).name.startswith("test_")
                     and name not in package.APPEARANCE_FILES)
    if missing:
        raise ValueError(f"Add {', '.join(missing)} to APPEARANCE_FILES in tools/dist/package.py or move it out")


def untracked(*paths):
    return set(filter(None, package.command(
        "git", "ls-files", "-z", "--others", "--exclude-standard", "--", *paths).split("\0")))


def inventory(requested):
    paths = (*SDK, *package.WHEEL_PATHS)
    tracked = set(package.command("git", "ls-files", "-z", "--", *paths).split("\0"))
    check_listed(untracked("examples/appearance"))
    new = untracked(*paths)
    # build.rs sees ignored files too. Reconcile its walk before Cargo can embed any.
    for base in SDK:
        for path in (ROOT / base).rglob("*"):
            if any(p.startswith(".") or p == "__pycache__" for p in path.relative_to(ROOT / base).parts):
                continue
            if path.is_symlink():
                raise ValueError(f"Remove SDK symlink {path}")
            name = path.relative_to(ROOT).as_posix()
            if path.is_file() and name not in tracked:
                new.add(name)
    extra = select(new, requested)
    sources = {}
    native = package.command("git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                             "--", "crates", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml")
    names = tracked | new | set(native.split("\0")) | {
        "sdk/python/" + name for name in ("LICENSE", "README.md", "pyproject.toml", "hatch_build.py")
    }
    for name in sorted(names - {""}):
        path = ROOT / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or indirect input {name}. Restore it or correct the inventory.")
        sources[name] = package.sha256(path)
    return extra, sources


def build(folder, requested):
    os.chdir(ROOT)
    extra, sources = inventory(requested)
    folder.mkdir(parents=True)
    rust = package.command("rustc", "-vV")
    host = next(line.split()[1] for line in rust.splitlines() if line.startswith("host:"))
    options = dict(CARGO_PROFILE_RELEASE_DEBUG="0", CARGO_PROFILE_RELEASE_STRIP="debuginfo")
    if sys.platform == "darwin":
        options["MACOSX_DEPLOYMENT_TARGET"] = "11.0"
    os.environ.update(options)
    if sys.platform == "linux":
        if "CARGO_TARGET_DIR" in os.environ:
            raise ValueError("Unset CARGO_TARGET_DIR for the manylinux build")
        subprocess.run(["bash", "tools/dist/build_manylinux.sh", host.split("-")[0]], check=True)
    else:
        subprocess.run(["cargo", "build", "--release", "--locked", "-p", "via-cli", "-p",
                        "via-terrain", "-p", "via-craft"], check=True)
    release = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release"
    programs = {name + EXE: package.sha256(release / (name + EXE)) for name in package.WHEEL_PROGRAMS}
    inputs = dict(sources=sources, programs=programs, profile="release", rust=rust, options=options,
                  flags=fingerprint({k: os.getenv(k) for k in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS")}))
    local = {"fingerprint": fingerprint(inputs), "inputs": inputs}
    build_wheel.build(folder, PIN, package.command("git", "rev-parse", "HEAD"),
                      sdk_extra=[p for p in extra if p.startswith("sdk/")],
                      runtime_extra=[p for p in extra if not p.startswith("sdk/")], local=local)
    if inventory(requested) != (extra, sources):
        raise ValueError("Inputs changed during build. Discard the output and rebuild.")
    print("Input fingerprint", local["fingerprint"])


def sdk_files(site):
    return {p.relative_to(site).as_posix(): package.sha256(p)
            for name in ("via", "viasdk") for p in (site / name).rglob("*")
            if p.is_file() and not {"__pycache__", "_runtime"}.intersection(p.relative_to(site).parts)}


def worker_files(site):
    """What the installed compiler gives a step. Craft stays on the host (craft.md §5)."""
    return {name: digest for name, digest in sdk_files(site).items() if not name.startswith("via/craft/")}


def compare(expected, actual):
    diff = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
    if diff:
        raise ValueError(f"Mixed or stale installation. Rebuild and use a fresh setup. Check {diff}")


def check_sources(sources, installed):
    """Bind the recorded source inventory to actual wheel and installation bytes."""
    expected = {}
    for name, digest in sources.items():
        if name.startswith(("sdk/python/via/", "sdk/python/viasdk/")):
            expected[name.removeprefix("sdk/python/")] = digest
        elif package.wheel_input(name) or (name != "examples/ford/README.md" and any(
                name == p or name.startswith(p + "/") for p in package.RUNTIME_PATHS)):
            expected["via/_runtime/" + name.replace("engines/godot/", "integrations/godot/")] = digest
    compare(expected, {k: v for k, v in installed.items() if k in expected or
                       not k.startswith("via/_runtime/") or
                       k.startswith(("via/_runtime/lib/", "via/_runtime/integrations/",
                                     "via/_runtime/examples/"))})


WORLD = """name = "readback"
extent = [0,0,4,4]
pack = "primitive"
[field.height]
role = "surface"
base = 0
[step.probe]
when = "lint"
worker = true
command = ["python","-m","viasdk","steps/probe.py"]
"""

PROBE = """def lint(step):
    import sys, via, viasdk
    step.info("sdk", "step.probe", "Worker identity", "Compare with the selected environment.",
              explain="Read back both modules from the carried SDK and check the interpreter.",
              data={"python": sys.executable, "via": via.__file__, "viasdk": viasdk.__file__})
"""

HOST = """import json, sys, via, viasdk
from importlib.metadata import version
print(json.dumps([sys.prefix, sys.executable, version("libvia"), via.__version__, viasdk.__version__,
                  via.PROTOCOL, str(via.runtime_path()), via.__file__, viasdk.__file__]))
"""


def check_worker(py, site, env):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        (work / "steps").mkdir()
        (work / "world.toml").write_text(WORLD, encoding="utf-8")
        (work / "steps/probe.py").write_text(PROBE, encoding="utf-8")
        for args in (["trust", "world.toml", "--yes"],
                     ["build", "world.toml", "--out", "base", "--store", "store"]):
            subprocess.run([py, "-IB", "-m", "via", *args], cwd=work,
                           env=dict(env, VIA_CONFIG_DIR=str(work / "config")), check=True,
                           stdout=subprocess.DEVNULL, timeout=60)
        report = json.loads((work / "base/diagnostics.json").read_bytes())
        rows = [d["data"] for d in report["diagnostics"] if d["code"] == "step.probe.sdk"]
        if len(rows) != 1 or not any(d["step"] == "probe" and d["ran"] for d in report["lints"]):
            raise ValueError("Worker readback did not run")
        row = rows[0]
        sdk = Path(row["via"]).resolve().parents[1]
        if (Path(row["python"]) != py or sdk.parent != work / "store/sdk"
                or Path(row["viasdk"]).resolve().parents[1] != sdk):
            raise ValueError(f"Wrong worker interpreter or SDK: {row}")
        compare(worker_files(site), sdk_files(sdk))
        return sdk.name


def environment(dest):
    scripts = dest / ("Scripts" if EXE else "bin")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("VIA_", "PYTHON"))}
    env.update(VIRTUAL_ENV=str(dest), PATH=os.pathsep.join([str(scripts), os.environ["PATH"]]),
               VIA_CONFIG_DIR=str(dest / "config"), PYTHONSAFEPATH="1", PYTHONDONTWRITEBYTECODE="1")
    if (dest / "config/config.toml").exists():
        raise ValueError("Remove program overrides or select a fresh environment")
    return scripts / ("python" + EXE), env


def payload(site):
    return {p.relative_to(site).as_posix(): package.sha256(p)
            for d in ("via", "viasdk") for p in (site / d).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def check_cached_sdk(site, folder):
    # The compiler unpacks the carried SDK lazily, then trusts the completion marker.
    if folder.exists():
        if not (folder / ".complete").is_file():
            raise ValueError(f"Incomplete cached SDK at {folder}. Use a fresh store.")
        try:
            compare(worker_files(site), sdk_files(folder))
        except ValueError as exc:
            raise ValueError(f"Damaged cached SDK at {folder}. Use a fresh store. {exc}") from exc


def verify(dest, record, probe=True):
    py, env = environment(dest)
    site = dest / record["site"]
    compare(record["payload"], payload(site))
    for script, digest in record["scripts"].items():
        if package.sha256(py.parent / script) != digest:
            raise ValueError(f"Unexpected launcher {script}")
    marker = json.loads((site / MARKER).read_bytes())
    wheel = record.get("wheel")
    if wheel:
        if package.sha256(Path(wheel)) != record["sha256"]:
            raise ValueError(f"Wheel changed since setup: {wheel}")
        local = marker["local"]
        if fingerprint(local["inputs"]) != local["fingerprint"]:
            raise ValueError("Invalid local input fingerprint")
        check_sources(local["inputs"]["sources"], record["payload"])
        for name, digest in local["inputs"]["programs"].items():
            if record["payload"]["via/_runtime/bin/" + name] != digest:
                raise ValueError(f"Stale binary {name}")
        store = local["fingerprint"]
    else:
        if "local" in marker:
            raise ValueError("Expected the public release")
        store = "release-" + fingerprint(record["payload"])
    env["VIA_DEV_STORE"] = str(dest.parent / "stores" / store)
    got = json.loads(subprocess.check_output([py, "-IB", "-c", HOST], env=env))
    if got != [str(dest), str(py), PIN, PIN, PIN, "via-step-1", str(site / "via/_runtime"),
               str(site / "via/__init__.py"), str(site / "viasdk/__init__.py")]:
        raise ValueError(f"Wrong interpreter or SDK: {got}")
    for cmd in ([py.parent / ("via" + EXE)], [py, "-IB", "-m", "via"]):
        if subprocess.check_output([*cmd, "--version"], env=env, text=True).strip() != "via " + marker["version"]:
            raise ValueError("Engine version differs from the runtime marker")
    if probe or "worker" not in record:
        worker = check_worker(py, site, env)
        if worker != record.setdefault("worker", worker):
            raise ValueError("Worker SDK changed since setup. Use a fresh installation.")
    check_cached_sdk(site, Path(env["VIA_DEV_STORE"]) / "sdk" / record["worker"])
    if probe:
        print("Worker SDK", record["worker"])
        print("Store", env["VIA_DEV_STORE"])
    return env


def setup(dest, wheel):
    py, env = environment(dest)
    if wheel:
        wheel = wheel.resolve(strict=True)
        with zipfile.ZipFile(wheel) as z:
            if "local" not in json.loads(z.read(MARKER)):
                raise ValueError("Expected a development wheel. Rebuild with dev.py build.")
    dest.mkdir(parents=True)
    subprocess.run(["uv", "venv", "--no-config", "--python", "3.12", dest], check=True)
    subprocess.run(["uv", "pip", "install", "--no-config", "--python", py, "--only-binary", ":all:",
                    "--link-mode", "copy", wheel or "libvia==" + PIN], check=True)
    subprocess.run(["uv", "pip", "check", "--no-config", "--python", py], check=True)
    site = Path(subprocess.check_output(
        [py, "-IB", "-c", "import sysconfig; print(sysconfig.get_path('platlib'))"], env=env, text=True).strip())
    record = dict(site=str(site.relative_to(dest)), payload=payload(site),
                  scripts={name + EXE: package.sha256(py.parent / (name + EXE))
                           for name in ("via", "via-terrain", "via-cavern")})
    if wheel:
        with zipfile.ZipFile(wheel) as z:
            compare({n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()
                     if n.startswith(("via/", "viasdk/")) and not n.endswith("/")}, record["payload"])
        record.update(wheel=str(wheel), sha256=package.sha256(wheel))
    verify(dest, record)
    (dest / "via-install.json").write_text(json.dumps(record, sort_keys=True), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("build", "setup", "verify", "run"):
        p = commands.add_parser(name)
        p.add_argument("dest", type=Path)
        if name == "build":
            p.add_argument("--include", action="append", default=[])
        elif name == "setup":
            p.add_argument("--wheel", type=Path)
        elif name == "run":
            p.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    dest = args.dest.resolve()
    if args.action == "build":
        build(dest, args.include)
    elif args.action == "setup":
        setup(dest, args.wheel)
    else:
        record = json.loads((dest / "via-install.json").read_bytes())
        env = verify(dest, record, args.action == "verify")
        if args.action == "run":
            if not args.command:
                parser.error("run needs a command")
            exe = shutil.which(args.command[0], path=env["PATH"])
            if not exe:
                parser.error(f"Missing executable {args.command[0]}")
            args.command[0] = exe
            return subprocess.run(args.command, env=env).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
