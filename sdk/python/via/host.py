"""Build and check from a Python host using the installed wheel's native CLI.

The compiler owns trust, diagnostics and validation. Build into a fresh directory
when the last good output must stay available during an edit.
"""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess

import via


@dataclass(frozen=True)
class Build:
    """Snapshot taken after a successful check. The caller owns the directory."""

    path: Path
    manifest: dict
    diagnostics: dict

    @property
    def id(self) -> str:
        return self.manifest["id"]


class CommandError(subprocess.CalledProcessError):
    """A failed CLI command. diagnostics is None if no JSON report was written."""

    def __init__(self, process, stdout, stderr, diagnostics):
        super().__init__(process.returncode, process.args, output=stdout, stderr=stderr)
        self.diagnostics = diagnostics

    def __str__(self):
        return self.stderr.strip() or super().__str__()


def _run(*args, timeout):
    program = via.runtime_path() / "bin" / ("via.exe" if os.name == "nt" else "via")
    # Start the native child directly so the handle we cancel belongs to the
    # compiler on Windows too. The console entry point can replace its caller.
    with subprocess.Popen([program, *args, "--json"], env=via._wheel_env(),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            stdout, stderr = child.communicate(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            child.terminate()
            try:
                child.communicate(timeout=6)  # allow the compiler's five-second step cleanup
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate()
            raise
    try:
        report = json.loads(stdout)
    except (ValueError, UnicodeError):
        report = None
    if child.returncode:
        raise CommandError(child, stdout, stderr.decode("utf-8", errors="replace"), report)
    if not isinstance(report, dict) or report.get("format") != "via-diagnostics-1" or report.get("status") != 0:
        raise ValueError(f"Invalid diagnostic report from {program} {args[0]}")
    return report


def check(path, *, timeout=None) -> Build:
    """Run via check and load the verified manifest. timeout is in seconds."""
    path = Path(path).absolute()
    report = _run("check", path, timeout=timeout)
    manifest = json.loads((path / "manifest.json").read_bytes())
    if manifest.get("format") != "via-build-1":
        raise ValueError(f"Unsupported build format at {path}")
    return Build(path, manifest, report)


def build(world, *, out, store=None, changes=(), against=None, timeout=None) -> Build:
    """Build, then check. The timeout applies to each command, in seconds.

    Supply one change name or an ordered iterable. The returned diagnostics
    include the build's run diagnostics and lint execution status.
    """
    path = Path(out).absolute()
    args = ["build", Path(world).absolute(), "--out", path]
    if store is not None:
        args.extend(["--store", Path(store).absolute()])
    if against is not None:
        args.extend(["--against", Path(against).absolute()])
    for name in [changes] if isinstance(changes, str) else changes:
        args.extend(["--change", name])
    report = _run(*args, timeout=timeout)
    checked = check(path, timeout=timeout)
    return Build(path, checked.manifest, report)
