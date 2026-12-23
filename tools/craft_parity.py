"""Replay the same offline geometry requests on the native and WASI programs."""

import json
from pathlib import Path
import struct
import subprocess
import sys


def check(native, wasm):
    commands = []
    expected = []

    def request(op, result, data=b"", **args):
        commands.append(json.dumps(dict(op=op, **args)).encode() + b"\n" + data)
        expected.append(result)

    request("cut", None, points=[[0, 0], [4, 0], [4, 0.57], [0, 0.57]], loops=[[0, 1, 2, 3]], split=False)
    # A pierced plate with an interior station, then two overlapping pen strokes.
    rings = [[0, 1, 2, 3], [4, 5, 6, 7]]
    request("cut", None, points=[[0, 0], [6, 0], [6, 5], [0, 5], [1, 1], [2, 1],
                                 [2, 2], [1, 2], [4, 3]], loops=rings, split=False)
    strokes = [[0, 1], [3, 1], [3, 2], [0, 2], [1, 0], [2, 0], [2, 3], [1, 3]]
    request("cut", None, points=strokes, loops=rings, split=True)
    request("cut", None, points=strokes, loops=rings, split=False)
    request("index", 1, struct.pack("<9d", 0, 0, 0, 4, 0, 0, 0, 4, 0), count=1)
    hit = [[1, 1, 0], [0, 0, 1], 0, 2]
    request("ray", hit, id=1, origin=[1, 1, 2], direction=[0, 0, -1], limit=2)
    request("ray", None, id=1, origin=[1, 1, 2], direction=[0, 0, -1], limit=1)
    request("nearest", hit, id=1, point=[1, 1, 2])
    request("index", 2, struct.pack("<9d", 1, 0, -1, 1, 2, 1, 1, 2, -1), count=1)
    request("overlap", True, id=1, other=2)
    request("release", None, id=1)
    request("nearest", None, id=1, point=[0, 0, 0])
    data = b"".join(commands)
    a = subprocess.check_output([native], input=data)
    b = subprocess.check_output(["node", Path(__file__).with_suffix(".mjs"), wasm], input=data)
    assert a == b, "WASI and native geometry responses differ"
    responses = list(map(json.loads, a.splitlines()))
    assert len(responses) == len(expected)
    cap = responses[0]["ok"]
    assert len(cap["faces"]) == 2 and cap["owners"] == [[0], [0]]
    pierced, ink = responses[1]["ok"], responses[2]["ok"]
    assert any(8 in face for face in pierced["faces"])
    assert sorted(pierced["owners"]) == [[0]] * 10 + [[0, 1]] * 2
    assert len(ink["points"]) == 12 and ink["owners"].count([0, 1]) == 2
    assert "error" in responses[3] and "error" in responses[-1]
    assert [r["ok"] for r in responses[4:-1]] == expected[4:-1]
    print(f"{len(responses)} identical responses")


if __name__ == "__main__":
    check(*sys.argv[1:])
