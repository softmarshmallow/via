"""GLB 2.0 container for the two self-contained drawings."""

import json
import struct


def glb(scene, payload):
    doc = dict(asset={"version": "2.0"}, scene=0, buffers=[{"byteLength": len(payload)}], **scene)
    text = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    text += b" " * (-len(text) % 4)
    body = bytes(payload) + bytes(-len(payload) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(body) + len(text), len(text), b"JSON")
        + text
        + struct.pack("<I4s", len(body), b"BIN\0")
        + body
    )
