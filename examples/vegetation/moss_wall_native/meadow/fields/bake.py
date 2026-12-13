"""Export Via's post arrays as one linear RGBA8 texture. Requires NumPy and Pillow."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TEXTURE = HERE.parent / "fields.png"


def bake(source, via, lib, threads=1):
    # Independent stores also exercise reproducibility without warm-cache hits.
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        world = root / "world.toml"
        world.write_text(source, encoding="utf-8")
        out = root / "build"
        subprocess.run(
            [via, "build", world, "--threads", str(threads), "--out", out,
             "--store", root / "store"],
            env={**os.environ, "VIA_LIB": str(lib.resolve())}, check=True,
        )
        fields = json.loads((out / "manifest.json").read_bytes())["fields"]
        data = np.stack([
            np.load(out / fields[key]["file"], allow_pickle=False)
            for key in ("cover", "pigment", "wear")
        ], axis=-1)
        if data.shape != (257, 257, 3) or not ((0 <= data) & (data <= 1)).all():
            raise ValueError("Expected three normalized scalar fields at 0.125 m spacing")
        # Via rows progress north. Texture rows progress toward Godot +Z (south).
        return np.rint(data[::-1] * 255).astype(np.uint8)


def verify(source, bake_world, rgb):
    np.testing.assert_array_equal(rgb, bake_world(source, threads=4))
    with Image.open(TEXTURE) as image:
        assert image.mode == "RGBA"
        np.testing.assert_array_equal(np.asarray(image)[:, :, :3], rgb)
        assert image.getchannel("A").getextrema() == (255, 255)
    cover, pigment, wear = rgb.transpose(2, 0, 1)
    assert (wear.max(axis=1) == 255).all() and (cover[wear == 255] == 0).all()
    assert (wear[:, [0, -1]] == 0).all() and (cover[:, [0, -1]] > 0).all()
    assert wear[0, 154] == wear[128, 134] == wear[-1, 112] == 255
    assert (0 < wear[128]).sum() > (wear[128] == 255).sum()
    assert pigment.std() > 25 and np.abs(np.diff(pigment.astype(int))).mean() < 10

    changed = bake_world(source.replace("seed = 'pigment'", "seed = 'autumn'"))
    np.testing.assert_array_equal(rgb[:, :, ::2], changed[:, :, ::2])
    assert (changed[:, :, 1] != pigment).mean() > 0.9

    # A spur stops just short of the centreline. The wear bands must join.
    crossed = bake_world(source + """
[feature.crossing]
kind = "footpath"
path = [[-9, 0], [0.42, 0]]
""")
    assert (crossed[:, :, 2] >= wear).all()
    assert (crossed[128, 56:135, 2] == 255).all()
    assert (crossed[128, 56:135, 0] == 0).all()
    assert wear[128, 56] == 0
    np.testing.assert_array_equal(crossed[:, :, 1], pigment)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--via", default="target/debug/via")
    parser.add_argument("--lib", type=Path, default=Path("lib"))
    parser.add_argument("--check", action="store_true", help="verify without overwriting")
    args = parser.parse_args()
    source = (HERE / "world.toml").read_text(encoding="utf-8")

    def build(text, threads=1):
        return bake(text, args.via, args.lib, threads)

    rgb = build(source)
    if args.check:
        verify(source, build, rgb)
        print("Meadow field checks passed")
    else:
        Image.fromarray(rgb).convert("RGBA").save(TEXTURE)


if __name__ == "__main__":
    main()
