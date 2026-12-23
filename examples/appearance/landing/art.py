"""Original compass landing. Draw in the panel's east/north frame, in millimetres."""

from functools import lru_cache
from io import BytesIO
import json
import struct

import numpy as np
from PIL import Image, ImageFilter


SIZE = 512
GRAIN_SEED = 155


def png(data):
    output = BytesIO()
    Image.fromarray(data).save(output, format="PNG", compress_level=3)
    return output.getvalue()


@lru_cache(maxsize=1)
def materials():
    """Two stone colours, a protected inlay and the separate old spill."""
    row, col = np.indices((SIZE, SIZE))
    x = (col+.5)*(2000/SIZE)-1000
    y = 1000-(row+.5)*(2000/SIZE)
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)
    rim = np.maximum(abs(x), abs(y))
    random = np.random.default_rng(GRAIN_SEED)
    grain = random.normal(0, 4, x.shape)

    def clouds(n):
        small = random.integers(0, 256, (n, n), dtype=np.uint8)
        return np.asarray(Image.fromarray(small).resize((SIZE, SIZE), Image.Resampling.BICUBIC),
                          dtype=float)/128-1

    stone = 9*clouds(9) + 5*clouds(44) + grain
    patina = clouds(7)+.4*clouds(28)+.22*clouds(98)
    joint_x = x % 270
    joint_y = y % 270
    seam = np.minimum(abs(joint_x-135), abs(joint_y-135))
    tile = ((np.floor((x+135)/270) + 3*np.floor((y+135)/270)) % 5) * 3
    bronze = [220, 168, 83]+(grain+7*patina)[:, :, None]
    enamel = [22, 68, 74]+(grain+5*patina)[:, :, None]
    dry = [204, 179, 136]+(stone+tile)[:, :, None]
    wet = [88, 110, 95]+(stone+16*patina+tile*.45)[:, :, None]
    for ground in (dry, wet):
        ground[seam < 7] -= 42
        ground[seam < 4] = [52, 59, 53]
        ground[(seam > 7) & (seam < 10) & (joint_y > 135)] += 18
        ground[grain < -10] *= .73

    # Eight-point rose. The short points and the two halves catch different light.
    inlay = enamel.copy()
    for r in (55, 241, 275, 316):
        ring = abs(radius-r) < (8 if r == 316 else 4)
        inlay[ring] = bronze[ring]
    ticks = (radius > 246) & (radius < 272) & (np.cos(48*angle) > .74)
    inlay[ticks] = bronze[ticks]
    delta = (angle+np.pi/8) % (np.pi/4)-np.pi/8
    length = np.where(np.cos(4*angle) > 0, 223, 165)
    rose = (radius*np.cos(delta)/length + radius*np.abs(np.sin(delta))/39 < 1)
    inlay[rose] = bronze[rose]
    inlay[rose & (delta < 0)] *= .64
    inlay[radius < 29] = [248, 219, 139]
    border = rim > 908
    trim = (abs(rim-922) < 5) | (abs(rim-978) < 6)
    diamond = abs((np.minimum(abs(x), abs(y))+72) % 144-72) + abs(rim-950) < 17
    inlay[border & (trim | diamond)] = bronze[border & (trim | diamond)]
    protected = (radius < 325) | border

    # A saved spill. Its outline and concentration survive a change of present shelter.
    spill = np.minimum.reduce((np.hypot(x+35, (y+434)*1.5)-116, np.hypot(x-75, y+467)-66,
                               np.hypot(x+97, y+495)-67, np.hypot(x-151, y+530)-21,
                               np.hypot(x+189, y+565)-14, np.hypot(x+221, y+525)-7))
    spill += 28*clouds(27)+12*clouds(58)+4*clouds(163)
    stain = np.clip((10-spill)/18, 0, 1) * np.clip(.68+clouds(65)*.08+patina*.09, .55, .8)
    stain[abs(spill+7) < 5] *= 1.28
    rust = [129, 49, 20]+(stone+patina*13)[:, :, None]
    rust[seam < 6] *= .48
    return dry, wet, inlay, protected, stain[:, :, None], rust, patina


@lru_cache(maxsize=16)
def finish(open_columns, open_rows, saved):
    dry, wet, inlay, protected, stain, rust, patina = materials()
    exposed = np.asarray(open_columns)[None, :] | np.asarray(open_rows)[:, None]
    # Feather only the transition, leaving the two geometric samples well inside each region.
    soft = Image.fromarray(np.uint8(exposed)*255)
    falloff = np.asarray(soft.filter(ImageFilter.GaussianBlur(4)), dtype=float)/255
    blend = np.clip(falloff + 2.4*falloff*(1-falloff)*patina, 0, 1)[:, :, None]
    colour = wet*blend+dry*(1-blend)
    if saved:
        colour = colour*(1-stain) + rust*stain
    colour[protected] = inlay[protected]
    return png(np.uint8(np.clip(colour, 0, 255)))


@lru_cache(maxsize=16)
def panel(texture, thickness_mm):
    """One self-contained glTF. The drawing names a 2 m square top at local Y = 0."""
    positions, normals, uv = [], [], []
    corners = [(x, h, z) for h in (0, -thickness_mm/1000)
               for x, z in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    for face, normal in (((0, 1, 2, 3), (0, 1, 0)), ((7, 6, 5, 4), (0, -1, 0)),
                         ((0, 4, 5, 1), (-1, 0, 0)), ((1, 5, 6, 2), (0, 0, 1)),
                         ((2, 6, 7, 3), (1, 0, 0)), ((3, 7, 4, 0), (0, 0, -1))):
        for index in (0, 1, 2, 0, 2, 3):
            x, h, z = corners[face[index]]
            positions.append((x, h, z))
            normals.append(normal)
            uv.append(((x+1)/2, (z+1)/2) if normal[1] == 1 else ((index//2), .015))
    binary = bytearray()
    views, accessors = [], []
    for rows in (positions, normals, uv):
        arr = np.asarray(rows, dtype="<f4")
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=arr.nbytes))
        binary.extend(arr.tobytes())
        accessors.append(dict(bufferView=len(views)-1, componentType=5126, count=len(rows),
                              type=f"VEC{arr.shape[1]}", min=arr.min(0).tolist(), max=arr.max(0).tolist()))
    views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(texture)))
    binary.extend(texture)
    doc = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), material=0)])],
               materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0,
                                                        roughnessFactor=.78))],
               textures=[dict(source=0)], images=[dict(bufferView=3, mimeType="image/png")],
               buffers=[dict(byteLength=len(binary))], bufferViews=views, accessors=accessors)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" "*(-len(text) % 4)
    binary.extend(bytes(-len(binary) % 4))
    return (struct.pack("<4s3I4s", b"glTF", 2, 28+len(text)+len(binary), len(text), b"JSON")
            + text + struct.pack("<I4s", len(binary), b"BIN\0") + binary)
