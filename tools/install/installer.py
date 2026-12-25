"""Install a complete Via distribution and optionally a Godot loader on macOS or Linux."""

import argparse
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tomllib

SOURCE = Path(__file__).resolve().parents[2]
PLUGIN = Path("addons/via_loader")
MARK = ".via-install"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def separate(a, b):
    require(not (a.is_relative_to(b) or b.is_relative_to(a)), f"paths overlap — {a} and {b}")


def destination(path):
    require(not path.is_symlink(), f"{path} is a symbolic link")
    path = path.resolve()
    separate(path, SOURCE)
    require(not path.exists() or path.is_dir(), f"{path} is not a directory")
    return path


def editor_uid(path):
    source = path.with_suffix("")
    return (path.suffix == ".uid" and source.suffix in {".gd", ".gdshader", ".gdshaderinc"}
            and source.is_file() and path.is_file())


def contents(root, kind):
    """Fingerprint the managed payload separately from settings, a venv and editor UIDs."""
    files = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root)
        if name == Path(MARK):
            continue
        if kind == "prefix" and name.parts[0] in {"config", "python"}:
            continue
        require(not path.is_symlink(), f"unexpected link in {root} — {name}")
        if kind == "loader" and editor_uid(path):
            continue
        if path.is_file():
            with path.open("rb") as stream:
                files[str(name)] = hashlib.file_digest(stream, "sha256").hexdigest()
        elif path.is_dir():
            files[str(name)] = "directory"
        else:
            raise ValueError(f"unexpected file in {root} — {name}")
    return {"format": f"via-{kind}-1", "files": files}


def verify(root, kind):
    if not root.exists() or not any(root.iterdir()):
        return
    marker = root / MARK
    message = f"{root} has no verifiable Via ownership record. Keep it and choose a new destination."
    require(marker.is_file() and not marker.is_symlink(), message)
    try:
        record = json.loads(marker.read_bytes())
    except ValueError:
        raise ValueError(message) from None
    require(record == contents(root, kind), f"{root} has local changes. Save them before updating.")
    if kind == "prefix":
        for name in ("config", "python", "config/config.toml"):
            require(not (root / name).is_symlink(), f"unexpected link at {root / name}")
        config = root / "config/config.toml"
        if config.exists():
            programs = tomllib.loads(config.read_text(encoding="utf-8")).get("program", {})
            require(isinstance(programs, dict), f"invalid program table in {config}")


@contextmanager
def stage(target):
    """Use a sibling for same-filesystem renames. An interrupted job keeps its backup."""
    work = target.with_name(f".{target.name}.via-update")
    work.mkdir(mode=0o700, parents=True)
    try:
        payload = work / "next"
        payload.mkdir()
        yield payload
    except BaseException:
        if (work / "previous").exists():
            print(f"Recovery required. Keep the backup at {work / 'previous'}", file=sys.stderr)
        else:
            shutil.rmtree(work)
        raise
    else:
        shutil.rmtree(work)


def publish(payload, target, undo):
    backup = payload.parent / "previous"
    if target.exists():
        target.rename(backup)
        undo.callback(backup.rename, target)
    payload.rename(target)
    undo.callback(target.rename, payload)


def copy_source(directory, dest):
    """Install indexed files in a checkout, or the same tree from a clean source archive."""
    root = SOURCE / directory
    if (SOURCE / ".git").exists():
        files = subprocess.check_output(["git", "ls-files", "-z", "--", "."], cwd=root)
        names = [Path(os.fsdecode(name)) for name in files.split(b"\0") if name]
    else:
        names = [p.relative_to(root) for p in root.rglob("*") if p.is_file()
                 and "__pycache__" not in p.parts and p.name != ".DS_Store" and p.suffix != ".pyc"]
    require(names, f"no distribution files in {root}")
    for name in names:
        src = root / name
        require(src.resolve() == src, f"source contains a symbolic link at {src}")
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest / name)


def write_shell(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + text + "\n", encoding="utf-8")
    path.chmod(0o755)


def build(payload, prefix, python):
    """The launchers refer to final absolute paths. Quote them as shell literals."""
    subprocess.run(["cargo", "build", "--release", "--locked", "-p", "via-cli", "-p", "via-terrain"],
                   cwd=SOURCE, check=True)
    release = SOURCE / os.getenv("CARGO_TARGET_DIR", "target") / "release"
    (payload / "libexec").mkdir()
    for name in ("via", "via-terrain"):
        require(os.access(release / name, os.X_OK), f"build left no executable at {release / name}")
        shutil.copy2(release / name, payload / "libexec" / name)
    for name in ("LICENSE", "ASSETS.md", "tools/packgen/packgen.py", "tools/caverns/author.py",
                 "engines/gltf/export.py", "engines/usd/export.py"):
        (payload / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / name, payload / name)
    copy_source("lib", payload / "lib")
    require((payload / "lib/land/caverns/plan.py").is_file(), "incomplete cavern library")
    (payload / ".gitignore").write_text("*\n")
    base = shlex.quote(str(prefix))
    write_shell(payload / "env.sh", f'''case ":$PATH:" in
    *:{base}/bin:*) ;;
    *) PATH={base}/bin:"$PATH"; export PATH ;;
esac''')
    write_shell(payload / "bin/via", f'''VIA_CONFIG_DIR=${{VIA_CONFIG_DIR:-{base}/config}}
export VIA_CONFIG_DIR
exec {base}/libexec/via "$@"''')
    command = shlex.join([str(p) for p in (python, "-IB", prefix / "tools/caverns/author.py",
                                            "--via", prefix / "bin/via", "--lib", prefix / "lib")])
    write_shell(payload / "bin/via-cavern", f'exec {command} "$@"')
    if (prefix / "config").is_dir():
        shutil.copytree(prefix / "config", payload / "config", symlinks=True)
    else:
        (payload / "config").mkdir()


def check_python(python):
    if subprocess.run([python, "-I", "-c",
                       "import sys, numpy; sys.exit(sys.version_info < (3, 11))"]).returncode:
        raise ValueError(f"{python} must be Python 3.11 or later with NumPy")


def managed_python(prefix):
    # A venv embeds its absolute path, so create it at its final location under rollback.
    folder = prefix / "python"
    python = folder / "bin/python"
    if not folder.exists():
        if shutil.which("uv"):
            subprocess.run(["uv", "venv", "--python", "3.12", folder], check=True)
            subprocess.run(["uv", "pip", "install", "--python", python, "numpy>=1.26"], check=True)
        else:
            subprocess.run([sys.executable, "-I", "-m", "venv", folder], check=True)
            subprocess.run([python, "-I", "-m", "pip", "install", "numpy>=1.26"], check=True)
    check_python(python)


def install(args):
    prefix = destination(args.prefix)
    verify(prefix, "prefix")
    if args.uninstall:
        require(not (args.godot or args.python), "--uninstall takes only --prefix")
        require((prefix / MARK).is_file(), f"no installation at {prefix}")
        with stage(prefix) as payload:
            verify(prefix, "prefix")
            prefix.rename(payload.parent / "previous")
        print(f"Removed {prefix}. The project loader and shell profile are unchanged.")
        return

    loader = None
    if args.godot:
        project = args.godot.resolve()
        require((project / "project.godot").is_file(), f"{project} holds no project.godot")
        require(not (project / "addons").is_symlink(), "the addons directory is a symbolic link")
        loader = destination(project / PLUGIN)
        separate(prefix, loader)
        verify(loader, "loader")

    python = prefix / "python/bin/python"
    if args.python:
        path = shutil.which(args.python)
        require(path, f"cannot find interpreter {args.python}")
        python = Path(path).absolute()  # Preserve the venv path through its Python symlink.
        check_python(python)

    with ExitStack() as workspace, ExitStack() as undo:
        staged = workspace.enter_context(stage(prefix))
        if loader:
            plugin = workspace.enter_context(stage(loader))
            copy_source(Path("engines/godot") / PLUGIN, plugin)
            require((plugin / "plugin.cfg").is_file(), "missing Godot plugin.cfg")
            (plugin / MARK).write_text(json.dumps(contents(plugin, "loader"), sort_keys=True))
        build(staged, prefix, python)
        (staged / MARK).write_text(json.dumps(contents(staged, "prefix"), sort_keys=True))
        # Re-check after the potentially long build, just before moving either destination.
        verify(prefix, "prefix")
        publish(staged, prefix, undo)
        previous_python = staged.parent / "previous/python"
        if previous_python.is_dir():
            previous_python.rename(prefix / "python")
            undo.callback((prefix / "python").rename, previous_python)
        if not args.python:
            managed_python(prefix)
        config = dict(os.environ, VIA_CONFIG_DIR=str(prefix / "config"))
        via = prefix / "bin/via"
        for program, path in (("python", python), ("via-terrain", prefix / "libexec/via-terrain")):
            subprocess.run([via, "config", "program", program, path], check=True, env=config)
        version = subprocess.check_output([via, "--version"], env=config, text=True).strip()
        if loader:
            verify(loader, "loader")
            for uid in loader.rglob("*.uid"):
                if editor_uid(uid):
                    new = plugin / uid.relative_to(loader)
                    require(new.with_suffix("").is_file(), f"review UID for a retired file at {uid}")
                    require(not new.exists() or new.read_bytes() == uid.read_bytes(),
                            f"conflicting editor UID at {uid}")
                    shutil.copy2(uid, new)
            publish(plugin, loader, undo)
        undo.pop_all()

    print(f"Installed {version} at {prefix}\nActivate with  . {shlex.quote(str(prefix / 'env.sh'))}")
    if loader:
        print(f"Installed {loader}. Enable via loader in Project Settings → Plugins.")
    if os.getenv("VIA_LIB"):
        print("VIA_LIB takes precedence over this installation. Unset it to use the installed libraries.")


def interrupted(signum, frame):
    raise InterruptedError(f"received signal {signum}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="install.sh", description=__doc__, allow_abbrev=False)
    parser.add_argument("--prefix", type=Path, default=Path.home() / ".via", help="install directory")
    parser.add_argument("--godot", type=Path, help="project to receive the loader")
    parser.add_argument("--python", help="existing Python 3.11+ interpreter with NumPy")
    parser.add_argument("--uninstall", action="store_true", help="remove the verified prefix")
    signal.signal(signal.SIGTERM, interrupted)
    try:
        install(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"install.sh failed — {error}\n")
