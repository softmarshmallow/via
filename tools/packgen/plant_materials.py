"""Bake the original Via vegetation material pack.

Run with Python 3 and Pillow (11.3.0 used for the published PNGs):
    python3 tools/packgen/plant_materials.py

Use --output to generate into another directory for comparison. Pillow is
needed only to rebake the artwork. The pack uses the baked PNGs directly.
"""

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, PngImagePlugin

MATERIALS = Path(__file__).resolve().parents[2] / "lib/packs/vegetation/materials"
BARK_SIZE = 512
TISSUE_SIZE = 256
SPRAY_SIZE = 512
SPRAY_SCALE = 2


def mix(a, b, t):
    return a + (b - a) * t


def smooth(t):
    return t * t * (3 - 2 * t)


def clamp(value):
    return max(0.0, min(1.0, value))


class PeriodicNoise:
    """Smooth value noise on a grid with wrapping on both axes."""

    def __init__(self, width, height, rng):
        self.width = width
        self.height = height
        self.table = [[rng.random() for _ in range(width)] for _ in range(height)]

    def __call__(self, u, v):
        x = u * self.width
        y = v * self.height
        ix = math.floor(x)
        iy = math.floor(y)
        left = ix % self.width
        right = (ix + 1) % self.width
        top = self.table[iy % self.height]
        bottom = self.table[(iy + 1) % self.height]
        fraction = smooth(x - ix)
        return mix(
            mix(top[left], top[right], fraction),
            mix(bottom[left], bottom[right], fraction),
            smooth(y - iy),
        )


def bark():
    """Bake neutral color and relief for a 0.65 m by 1.02 m repeating bark surface."""
    rng = random.Random(760165)
    # Fissures have independent positions, lengths and widths. Shorter splits
    # often grow out of a longer fissure and fade as they move across the grain.
    splits = []
    for _ in range(38):
        u, v = rng.random(), rng.random()
        length = rng.uniform(0.038, 0.31)
        width = rng.uniform(0.0016, 0.009)
        depth = rng.uniform(0.00068, 0.0021)
        # Let a few deeper splits open out into broad, broken channels.
        if width > 0.007 and length > 0.17:
            width *= 1.48
            depth *= 1.24
        lean = rng.uniform(-0.033, 0.033)
        splits.append((u, v, length, width, depth, lean))
        if rng.random() < 0.36:
            offset = length * rng.uniform(-0.3, 0.3)
            splits.append(
                (
                    u + lean * offset / length,
                    v + offset,
                    length * rng.uniform(0.2, 0.48),
                    width * 0.58,
                    depth * 0.56,
                    rng.choice((-1, 1)) * rng.uniform(0.019, 0.037),
                )
            )

    bend = PeriodicNoise(12, 13, rng)
    wander = PeriodicNoise(17, 29, rng)
    warp = PeriodicNoise(26, 37, rng)
    width_noise = PeriodicNoise(40, 61, rng)
    mottling = PeriodicNoise(11, 17, rng)
    run = PeriodicNoise(36, 11, rng)
    fiber = PeriodicNoise(143, 29, rng)
    skin = PeriodicNoise(87, 79, rng)
    grit = PeriodicNoise(207, 193, rng)
    pores = PeriodicNoise(173, 243, rng)
    relief = []
    colors = []
    coords = [(p + 0.5) / BARK_SIZE for p in range(BARK_SIZE)]
    for v in coords:
        active_splits = []
        for center, start, length, width, depth, lean in splits:
            along = ((v - start + 0.5) % 1 - 0.5) / length
            if abs(along) < 0.5:
                taper = smooth(clamp((0.5 - abs(along)) / 0.18))
                drift = 0.017 * (bend(center, v) - 0.5)
                drift += 0.007 * (wander(center, v) - 0.5)
                axis = center + along * lean + drift
                wear = width_noise(center, v)
                local_width = width * (0.52 + 0.71 * wear) * (0.5 + 0.5 * taper)
                local_depth = depth * taper * (0.35 + 0.89 * wear)
                active_splits.append((axis, local_width, local_depth))
        for u in coords:
            grain_u = u + (bend(u, v) - 0.5) * 0.026 + (warp(u, v) - 0.5) * 0.006
            run_value = run(grain_u, v) - 0.5
            wood = fiber(grain_u + 0.005 * run_value, v) - 0.5
            grain = skin(grain_u, v) - 0.5
            fine = grit(grain_u, v) - 0.5
            patch = mottling(u, v) - 0.5
            pits = smooth(clamp((0.37 - pores(grain_u, v)) / 0.37))
            incision = 0.0
            hollow = 0.0
            fissure = 0.0
            for axis, width, depth in active_splits:
                across = abs((u - axis + 0.5) % 1 - 0.5) / width
                if across < 3.5:
                    groove = smooth(clamp(1 - across * 0.67)) ** 2
                    bed = smooth(1 - across / 3.5)
                    incision = max(incision, depth * groove)
                    hollow = max(hollow, depth * bed)
                    fissure = max(fissure, (0.7 * groove + 0.3 * bed) * depth / 0.0018)
            relief.append(
                0.0011 * run_value
                + 0.00056 * wood
                + 0.00032 * grain
                + 0.00006 * fine
                + 0.00031 * patch
                - 0.00016 * pits
                - 0.76 * incision
                - 0.69 * hollow
            )
            value = (
                115 + 11 * patch + 33 * run_value + 15 * wood + 12 * grain + 10 * fine
            )
            value -= 7 * pits + 41 * fissure
            # Preserve the original red-channel detail as the neutral tint basis.
            shade = round(value + (7 + 6 * patch + 2 * grain))
            colors.append((shade, shade, shade))
    color = Image.new("RGB", (BARK_SIZE, BARK_SIZE))
    color.putdata(colors)
    return color, bark_normals(relief)


def bark_normals(relief):
    """Encode signed glTF tangent-space normals as linear RGB."""
    normals = []
    step_u = 0.65 / BARK_SIZE
    step_v = 1.02 / BARK_SIZE
    for py in range(BARK_SIZE):
        above = ((py - 1) % BARK_SIZE) * BARK_SIZE
        row = py * BARK_SIZE
        below = ((py + 1) % BARK_SIZE) * BARK_SIZE
        for px in range(BARK_SIZE):
            left = row + (px - 1) % BARK_SIZE
            right = row + (px + 1) % BARK_SIZE
            # The PNG rows follow glTF V. A slope rising towards larger V
            # leans away from the +V bitangent and encodes green below 128.
            nx = (relief[left] - relief[right]) / (2 * step_u)
            ny = (relief[above + px] - relief[below + px]) / (2 * step_v)
            length = math.sqrt(nx * nx + ny * ny + 1)
            normals.append(
                tuple(round(127.5 + 127.5 * axis / length) for axis in (nx, ny, 1))
            )
    result = Image.new("RGB", (BARK_SIZE, BARK_SIZE))
    result.putdata(normals)
    return result


def quadratic(start, control, end, fraction):
    a = mix(start[0], control[0], fraction), mix(start[1], control[1], fraction)
    b = mix(control[0], end[0], fraction), mix(control[1], end[1], fraction)
    return mix(a[0], b[0], fraction), mix(a[1], b[1], fraction)


def point_along(start, angle, length):
    return start[0] + math.cos(angle) * length, start[1] + math.sin(angle) * length


def curve(start, end, bend):
    dx, dy = end[0] - start[0], end[1] - start[1]
    control = (start[0] + dx * 0.47 - dy * bend, start[1] + dy * 0.47 + dx * bend)
    return [quadratic(start, control, end, i / 24) for i in range(25)]


class Spray:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        size = SPRAY_SIZE * SPRAY_SCALE
        self.value = Image.new("L", (size, size), 0)
        self.coverage = Image.new("L", (size, size), 0)
        self.values = ImageDraw.Draw(self.value)
        self.alpha = ImageDraw.Draw(self.coverage)

    @staticmethod
    def scaled(points):
        return [(round(x * SPRAY_SCALE), round(y * SPRAY_SCALE)) for x, y in points]

    def stroke(self, points, width, shade):
        coords = self.scaled(points)
        self.values.line(coords, fill=shade, width=max(1, round(width * SPRAY_SCALE)))
        self.alpha.line(coords, fill=255, width=max(1, round(width * SPRAY_SCALE)))

    def leaf(self, root, angle, length, width, bend, shade):
        tip = point_along(root, angle, length)
        centerline = curve(root, tip, bend)
        left, right = [], []
        for index, point in enumerate(centerline):
            f = index / (len(centerline) - 1)
            profile = math.sin(math.pi * f**0.74) ** 0.93
            ripple = 1 + 0.04 * math.sin(f * math.tau * 4)
            left.append(
                point_along(point, angle - math.pi / 2, width * profile * ripple)
            )
            right.append(
                point_along(point, angle + math.pi / 2, width * profile * 0.81)
            )
        silhouette = self.scaled(left + right[::-1])
        self.alpha.polygon(silhouette, fill=255)
        self.values.polygon(silhouette, fill=shade - 13)
        self.values.polygon(self.scaled(left + centerline[::-1]), fill=shade + 10)
        # Soft side ribs and a tapered midrib survive at close range.
        for index in (4, 8, 12, 16):
            self.values.line(
                self.scaled([centerline[index], left[index + 3]]),
                fill=shade + 16,
                width=SPRAY_SCALE,
            )
            self.values.line(
                self.scaled([centerline[index], right[index + 3]]),
                fill=shade - 7,
                width=SPRAY_SCALE,
            )
        self.values.line(
            self.scaled(centerline[:-3]), fill=shade + 26, width=SPRAY_SCALE
        )

    def twig(self, root, tip, count, size):
        bend = self.rng.uniform(-0.33, 0.33)
        axis = curve(root, tip, bend)
        self.stroke(axis[:12], 2.3, 124)
        self.stroke(axis[11:], 1.5, 142)
        angle = math.atan2(tip[1] - root[1], tip[0] - root[0])
        for i in range(count):
            fraction = i / max(1, count - 1)
            side = (-1) ** i
            leaf_angle = angle + side * self.rng.uniform(0.57, 1.12)
            length = size * mix(1.0, 0.63, fraction) * self.rng.uniform(0.85, 1.18)
            self.leaf(
                axis[round(mix(4, 22, fraction))],
                leaf_angle,
                length,
                length * self.rng.uniform(0.18, 0.28),
                self.rng.uniform(-0.28, 0.28),
                self.rng.randint(147, 207),
            )
        self.leaf(
            tip,
            angle + self.rng.uniform(-0.32, 0.32),
            size * 0.63,
            size * 0.157,
            self.rng.uniform(-0.27, 0.27),
            self.rng.randint(170, 209),
        )

    def render(self, base, apex, bend, branches):
        spine = curve(base, apex, bend)
        self.stroke(spine[:14], 3.6, 123)
        self.stroke(spine[13:], 2.6, 144)
        for at, x, y, count, size in branches:
            self.twig(spine[at], (x, y), count, size)
        # Resize premultiplied grayscale, recover straight color, then fill the
        # hidden RGB with nearby colors so lower mips retain clean edges.
        target = (SPRAY_SIZE, SPRAY_SIZE)
        value = self.value.resize(target, Image.Resampling.LANCZOS)
        alpha = self.coverage.resize(target, Image.Resampling.LANCZOS)
        weight = alpha.filter(ImageFilter.GaussianBlur(5))
        nearby = value.filter(ImageFilter.GaussianBlur(5))
        pixels = [
            max(112, min(235, round(v * 255 / a)))
            if a >= 12
            else max(112, min(235, round(n * 255 / w)))
            if w >= 8
            else 169
            for v, a, n, w in zip(
                value.getdata(), alpha.getdata(), nearby.getdata(), weight.getdata()
            )
        ]
        value.putdata(pixels)
        return Image.merge("RGBA", (value, value, value, alpha))


def leaf_atlas():
    # Tuples encode attachment along the trunk, twig endpoint, count, and leaf
    # length. Separate compositions keep adjacent cards from looking stamped.
    compositions = (
        (
            (248, 470),
            (237, 127),
            -0.18,
            [
                (5, 101, 354, 6, 44),
                (8, 408, 328, 7, 54),
                (11, 114, 265, 7, 59),
                (14, 381, 230, 7, 56),
                (16, 110, 166, 6, 54),
                (19, 340, 144, 6, 52),
                (20, 159, 126, 4, 43),
                (23, 232, 80, 4, 46),
            ],
        ),
        (
            (142, 459),
            (343, 127),
            0.25,
            [
                (5, 99, 320, 6, 52),
                (7, 334, 355, 7, 58),
                (10, 148, 244, 6, 55),
                (12, 397, 275, 6, 51),
                (15, 210, 163, 7, 59),
                (18, 409, 204, 5, 49),
                (20, 384, 128, 4, 43),
                (22, 307, 93, 5, 54),
            ],
        ),
        (
            (318, 468),
            (175, 148),
            -0.20,
            [
                (5, 140, 387, 6, 52),
                (7, 420, 325, 6, 55),
                (10, 117, 278, 6, 48),
                (12, 389, 244, 8, 56),
                (16, 91, 208, 6, 46),
                (18, 279, 162, 6, 50),
                (19, 139, 138, 4, 41),
                (22, 193, 81, 4, 53),
            ],
        ),
        (
            (271, 465),
            (260, 119),
            0.12,
            [
                (7, 106, 323, 8, 50),
                (9, 398, 342, 8, 53),
                (11, 133, 252, 6, 64),
                (15, 386, 236, 7, 52),
                (17, 137, 137, 6, 52),
                (20, 320, 118, 6, 51),
                (20, 219, 124, 4, 45),
                (23, 243, 75, 4, 47),
            ],
        ),
    )
    atlas = Image.new("RGBA", (SPRAY_SIZE * 2, SPRAY_SIZE * 2))
    for i, (base, apex, bend, branches) in enumerate(compositions):
        tile = Spray(6138 + i * 30).render(base, apex, bend, branches)
        atlas.paste(tile, (i % 2 * SPRAY_SIZE, i // 2 * SPRAY_SIZE))
    return atlas


def leaf_tissue():
    """Seamless grayscale tissue for opaque leaf geometry."""
    rng = random.Random(62501)
    waviness = PeriodicNoise(3, 6, rng)
    broad = PeriodicNoise(5, 8, rng)
    cells = PeriodicNoise(46, 49, rng)
    speckle = PeriodicNoise(132, 115, rng)
    pixels = []
    for py in range(TISSUE_SIZE):
        for px in range(TISSUE_SIZE):
            u, v = (px + 0.5) / TISSUE_SIZE, (py + 0.5) / TISSUE_SIZE
            u += (waviness(u, v) - 0.5) * 0.055
            parallel_phase = u * 6 + 0.08 * math.sin(v * math.tau * 2)
            parallel = math.cos(parallel_phase * math.tau) ** 18
            angle = math.sin(u * math.tau * 3 + math.sin(v * math.tau) * 0.25)
            rib_phase = v * 10 + angle * 0.91 + broad(u, v) * 0.24
            ribs = ((1 + math.cos(rib_phase * math.tau)) * 0.5) ** 12
            pixels.append(
                round(
                    187
                    + (broad(u, v) - 0.5) * 17
                    + (cells(u, v) - 0.5) * 10
                    + (speckle(u, v) - 0.5) * 5
                    + parallel * 6
                    + ribs * 7
                )
            )
    result = Image.new("L", (TISSUE_SIZE, TISSUE_SIZE))
    result.putdata(pixels)
    return result.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument(
        "--output",
        type=Path,
        default=MATERIALS,
        help="destination for the four vegetation material PNGs",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    metadata = PngImagePlugin.PngInfo()
    metadata.add(b"sRGB", b"\x00")
    color, normal = bark()
    color.save(args.output / "ridged-bark.png", pnginfo=metadata, optimize=True)
    normal.save(args.output / "ridged-bark-normal.png", optimize=True)
    leaf_tissue().save(
        args.output / "leaf-surface.png", pnginfo=metadata, optimize=True
    )
    leaf_atlas().save(args.output / "leaf-sprays.png", pnginfo=metadata, optimize=True)


if __name__ == "__main__":
    main()
