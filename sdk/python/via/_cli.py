"""Launch the native programs packaged by the libvia platform wheel."""

import os
from pathlib import Path
import subprocess
import sys

from . import _wheel_env


_ROOT = Path(__file__).resolve().parent / "_runtime"


def _binary(name):
    path = _ROOT / "bin" / (name + ".exe" if os.name == "nt" else name)
    if not path.is_file() or not (_ROOT / "via-distribution.json").is_file():
        raise SystemExit(
            f"libvia: missing native {name} runtime. Install the libvia wheel for your platform."
        )
    return path


def _launch(*command):
    env = _wheel_env()
    args = [*command, *sys.argv[1:]]
    try:
        if os.name == "nt":
            return subprocess.run(args, env=env).returncode
        os.execve(args[0], args, env)
    except OSError as error:
        raise SystemExit(f"libvia: could not start {args[0]}: {error}") from error


def main():
    return _launch(_binary("via"))


def terrain():
    return _launch(_binary("via-terrain"))


def cavern():
    return _launch(
        sys.executable, "-ISB", _ROOT / "tools/caverns/author.py",
        "--via", _binary("via"), "--lib", _ROOT / "lib",
    )
