"""The locked via mark (round 4, 07): a block of land with a V-shaped valley cut through it. Black and white, to sit with the site.

Writes the vector versions, projected from the same solid and camera as the 3D render (via-mark-3d.png):
  public/brand/via-mark.svg        for dark backgrounds
  public/brand/via-mark-light.svg  for light backgrounds
  public/brand/via-mark-mono.svg   one colour (currentColor); the V is cut out
Run:  python3 design/logo/final.py
"""
import math, os, shutil
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
L, H, Z0, HALF = 1.5 * math.sqrt(2), 3.0, 0.35, 2.02     # half diagonal, height, valley floor, profile half width
K = (3.6 - Z0) / HALF                                     # valley slope
UT = (H - Z0) / K                                         # where the slope meets the top
VT = L - UT
CE, SE = math.cos(math.radians(30)), math.sin(math.radians(30))


def pt(u, v, z):  # u across the view, v towards the viewer
    return u, -(z * CE - v * SE)


def faces(s):
    return dict(
        side=[(s * L, 0, 0), (0, L, 0), (0, L, Z0), (s * UT, VT, H), (s * L, 0, H)],
        slope=[(0, L, Z0), (s * UT, VT, H), (s * UT, -VT, H), (0, -L, Z0)],
        top=[(s * L, 0, H), (s * UT, VT, H), (s * UT, -VT, H)])


A = [pt(*p) for s in (-1, 1) for f in faces(s).values() for p in f]
x0, x1 = min(p[0] for p in A), max(p[0] for p in A)
y0, y1 = min(p[1] for p in A), max(p[1] for p in A)
PAD = 2.0
k = (64 - 2 * PAD) / max(x1 - x0, y1 - y0)


def path(face):
    q = [pt(*p) for p in face]
    return "M" + "L".join(f"{32 + (x - (x0 + x1) / 2) * k:.2f} {32 + (y - (y0 + y1) / 2) * k:.2f}" for x, y in q) + "Z"


def write(name, body):
    with open(os.path.join(ROOT, "public", "brand", name), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="via">{body}</svg>\n')


def colour(l, r, top, ol, orr):
    out = ""
    for s, side, slope in ((-1, l, ol), (1, r, orr)):
        F = faces(s)
        for key, c in (("slope", slope), ("top", top), ("side", side)):
            out += f'<path d="{path(F[key])}" fill="{c}" stroke="{c}" stroke-width=".3" stroke-linejoin="round"/>'
    return out


write("via-mark.svg", colour("#e6e6e6", "#a3a3a3", "#ffffff", "#3a3a3a", "#575757"))
write("via-mark-light.svg", colour("#d6d6d6", "#949494", "#ededed", "#262626", "#424242"))
mono = "".join(f'<path d="{path(faces(s)[f])}"/>' for s in (-1, 1) for f in ("side", "top"))
write("via-mark-mono.svg", f'<g fill="currentColor" stroke="currentColor" stroke-width=".3" stroke-linejoin="round">{mono}</g>')
shutil.copy(os.path.join(ROOT, "public/brand/via-mark.svg"), os.path.join(ROOT, "public/favicon.svg"))
for n in ("via-mark.svg", "via-mark-light.svg"):
    shutil.copy(os.path.join(ROOT, "public/brand", n), os.path.join(ROOT, "src/assets", n))
