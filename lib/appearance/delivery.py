"""Select complete offline outputs in one local directory (Appearance §5).

One writer per destination. Readers resolve the pointer once and keep
that directory for every relative lookup. Keep older directories intact
for as long as a reader might still use them. The caller owns retention.
"""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
from typing import Callable, Mapping


class Held(ValueError):
    """Nothing new was selected. Read the earlier revision with selected()."""

    def __init__(self, reason, member=None):
        self.reason, self.member = reason, member
        super().__init__(f"Delivery held ({reason})" + (f" at {member}" if member else ""))


@dataclass(frozen=True, slots=True)
class Snapshot:
    source: str
    path: Path


def _inventory(files):
    if not files:
        raise ValueError("Supply the complete set of requested files.")
    seen = set()
    result = {}
    for name, data in files.items():
        if (not isinstance(name, str) or not name or any(c in name for c in "\\:\0")
                or name.startswith("/") or any(s in ("", ".", "..") for s in name.split("/"))
                or name.casefold() in seen or not isinstance(data, bytes)):
            raise ValueError("Supply distinct relative file names and bytes.")
        seen.add(name.casefold())
        result[name] = sha256(data).hexdigest()
    for name in seen:
        if any(str(p) in seen for p in PurePosixPath(name).parents):
            raise ValueError("A file cannot also be a directory.")
    return result


def _check(path, expected):
    """Compare the complete tree, including referenced images and buffers."""
    if path.is_symlink() or not path.is_dir():
        raise Held("missing_delivery")
    found = set()
    for file in path.rglob("*"):
        name = file.relative_to(path).as_posix()
        if file.is_symlink():
            raise Held("changed_contents", name)
        if file.is_dir():
            continue
        if (name not in expected or not file.is_file()
                or sha256(file.read_bytes()).hexdigest() != expected[name]):
            raise Held("changed_contents", name)
        found.add(name)
    if found != expected.keys():
        raise Held("missing_member", min(expected.keys() - found))


def selected(root) -> Snapshot | None:
    """Open one complete snapshot. Its source can be earlier than the last attempt."""
    root = Path(root).absolute()
    try:
        raw = (root / "selected.json").read_bytes()
    except FileNotFoundError:
        return None
    try:
        value = json.loads(raw)
        name, source, expected = value["directory"], value["source"], value["files"]
        if (not isinstance(name, str) or not name.startswith("revision-") or Path(name).name != name
                or not isinstance(source, str) or not source.strip() or not isinstance(expected, dict)
                or not expected):
            raise ValueError
    except (ValueError, TypeError, KeyError) as exc:
        raise Held("invalid_selection") from exc
    _check(root / name, expected)
    return Snapshot(source, root / name)


def _checkpoint(phase, path):
    """Private test barrier. No environment switches or sleeps in a real writer."""


def select(root, *, source: str, files: Mapping[str, bytes],
           verify: Callable[[Path], bool], candidate=None) -> Snapshot:
    """Install one reviewed group. Pass the intended bytes from the current request.

    The authoring host resolves permissions on every call, includes every
    binding and referenced file in files, and checks the staged result
    through verify. An optional separately prepared candidate must match
    the request in full. It is never the authority for the expected bytes.
    """
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Identify the requested source revision.")
    files = dict(files)
    expected = _inventory(files)
    if candidate is not None:
        _check(Path(candidate), expected)
    root = Path(root).absolute()
    root.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix="revision-", dir=root))
    pointer = root / (path.name + ".tmp")
    try:
        for name, data in files.items():
            target = path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                if name.endswith(".bin") and len(data) > 1:
                    half = len(data)//2
                    stream.write(data[:half])
                    stream.flush()
                    _checkpoint("during_external_buffer", path)
                    data = data[half:]
                stream.write(data)
            _checkpoint("wrote_member", target)
        if verify(path) is not True:
            raise Held("invalid_delivery")
        _check(path, expected)
        record = dict(directory=path.name, source=source, files=expected)
        with pointer.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, sort_keys=True)
        _checkpoint("verified_before_selection", path)
        _check(path, expected)
        pointer.replace(root / "selected.json")
    except Exception:
        pointer.unlink(missing_ok=True)
        shutil.rmtree(path)
        raise
    _checkpoint("selected_before_return", path)
    return Snapshot(source, path)
