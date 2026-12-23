"""Use the offline geometry program from this installation. See craft.md §6."""

import atexit
from collections import deque, namedtuple
import json
import operator
import os
from pathlib import Path
import subprocess
import threading
import weakref

import numpy as np


def _program():
    name = "via-craft.exe" if os.name == "nt" else "via-craft"
    source = Path(__file__).resolve()
    if source.parents[3].name == "sdk" and source.parents[2].name == "python":
        target = Path(os.getenv("CARGO_TARGET_DIR", source.parents[4] / "target"))
        release = Path(os.environ["VIA_BIN"]).parent if "VIA_BIN" in os.environ else target / "release"
        program = release / name
        if not program.is_file():
            raise RuntimeError(f"Missing {program}. Run cargo build --release -p via-craft.")
        return program.resolve()
    from via._cli import _binary

    return _binary("via-craft")


class _Session:
    """Send each mesh once. Its handle is valid only in this child process."""

    def __init__(self):
        self.pid = os.getpid()
        self.process = subprocess.Popen([_program()], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.expired = deque()
        self.unread = False
        atexit.register(self.close)

    def close(self):
        if self.pid == os.getpid():
            if self.unread:
                self.process.kill()  # Do not wait for a cut nobody will read.
            self.process.communicate()

    def exchange(self, request, block=b""):
        stream = self.process.stdin
        header = json.dumps(request, allow_nan=False, separators=(",", ":")).encode() + b"\n"
        if len(header) > 16 << 20:
            raise ValueError("Geometry request exceeds 16 MiB. Split the drawing into smaller cuts.")
        # An interrupt can arrive at any point until the reply is complete.
        self.unread = True
        try:
            stream.write(header)
            if len(block):
                stream.write(block)
            stream.flush()
            line = self.process.stdout.readline()
        except BrokenPipeError as exc:
            raise RuntimeError("Craft geometry stopped. Restart the drawing.") from exc
        if not line:
            raise RuntimeError("Craft geometry stopped. Check the drawing inputs and installed program.")
        self.unread = False
        response = json.loads(line)
        if "error" in response:
            raise ValueError(response["error"])
        return response["ok"]


_lock = threading.Lock()
_session = None


def _request(op, block=b"", *, session=None, **args):
    """Return the session with its answer. Another thread can replace the shared one."""
    global _session
    with _lock:
        if _session is not None and _session.unread:
            # The pipe may still hold that answer. The next query must not read it.
            _session.close()
            _session = None
        if session is not None and (session is not _session or session.pid != os.getpid()):
            raise RuntimeError("Index belongs to another process or an interrupted one. Build the index here.")
        if _session is None or _session.pid != os.getpid():
            _session = _Session()
        while _session.expired:
            _session.exchange(dict(op="release", id=_session.expired.popleft()))
        return _session, _session.exchange(dict(op=op, **args), block)


def triangulate(points, loops, split=False):
    """Index the convex hull and label each cell by its containing contours."""
    xy = np.asarray(points, dtype=float)
    if xy.ndim != 2 or xy.shape[1] != 2:
        raise ValueError("Give planar XY stations.")
    if not isinstance(split, bool):
        raise ValueError("Set split to True for overlapping strokes or False for separate cuts.")
    cuts = []
    for i, ring in enumerate(loops):
        try:
            indices = [operator.index(v) for v in ring]
        except TypeError as exc:
            raise ValueError(f"Contour {i} needs integer station indices.") from exc
        if any(v < 0 or v >= len(xy) for v in indices):
            raise ValueError(f"Contour {i} names a missing station. Check the zero-based indices.")
        cuts.append(indices)
    _, cut = _request("cut", points=xy.tolist(), loops=cuts, split=split)
    return cut["points"], cut["faces"], cut["owners"]


_Point = namedtuple("_Point", "x y z")


def _xyz(point):
    value = np.asarray(point, dtype=float)
    if value.shape != (3,) or not np.isfinite(value).all():
        raise ValueError("Give three finite components in the drawing frame.")
    return value.tolist()


def _hit(result):
    if result is None:
        return None, None, None, None
    point, normal, index, distance = result
    return _Point(*point), _Point(*normal), index, distance


class Index:
    def __init__(self, triangles):
        data = np.ascontiguousarray(triangles, dtype="<f8")
        if data.ndim != 3 or data.shape[1:] != (3, 3) or not len(data):
            raise ValueError("Restore the triangles. Expected a nonempty array of XYZ triples.")
        self._session, self._id = _request("index", memoryview(data).cast("B"), count=len(data))
        # Never acquire the transport lock or write to a pipe during garbage collection.
        weakref.finalize(self, self._session.expired.append, self._id)

    def ray_cast(self, origin, direction, distance=None):
        limit = None if distance is None else float(distance)
        _, hit = _request("ray", session=self._session, id=self._id, origin=_xyz(origin),
                          direction=_xyz(direction), limit=limit)
        return _hit(hit)

    def find_nearest(self, point):
        _, hit = _request("nearest", session=self._session, id=self._id, point=_xyz(point))
        return _hit(hit)

    def overlap(self, other):
        if other._session is not self._session:
            raise ValueError("Build both indices in the same process.")
        return _request("overlap", session=self._session, id=self._id, other=other._id)[1]
