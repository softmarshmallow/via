"""Packaged vegetation surfaces for UV-authored geometry."""

import re
from pathlib import Path

BARK_SURFACE = "ridged-bark"
BARK_NORMAL = "ridged-bark-normal"
NATURAL_BARK_SURFACE = "natural-oak-bark"
NATURAL_BARK_NORMAL = "natural-oak-bark-normal"
BARK_NORMAL_SCALE = 0.55
DEFAULT_BARK_TINT = "#FFF1D8"
LEAF_SURFACE = "leaf-sprays"
LEAF_TISSUE_SURFACE = "leaf-surface"
IVY_COLOR = "ivy029-color"
IVY_NEUTRAL = "ivy029-neutral"
MEADOW_BLADE = "meadow-blade"
MOSS_SURFACE = "moss-mat"
MOSS_COLOR = "moss001-mat-color"
MOSS_NEUTRAL = "moss001-mat-neutral"
MOSS_NORMAL = "moss001-mat-normal-gl"
MOSS_REPEAT_M = 0.45 * 432 / 2048
MOSS_NORMAL_SCALE = 0.65
MOSS_ROUGHNESS = 0.95
MATERIAL_DIR = (
    Path(__file__).resolve().parents[2] / "packs" / "vegetation" / "materials"
)
BARK_ACROSS_M = 0.65
BARK_ALONG_M = 1.02
NATURAL_BARK_ACROSS_M = 1.0
NATURAL_BARK_ALONG_M = 2.0


def _tint_factor(color, surface):
    if not isinstance(color, str) or re.fullmatch(r"#[0-9a-fA-F]{6}", color) is None:
        raise ValueError(f"{surface} tint must be an sRGB color written as #RRGGBB")
    factor = []
    for offset in (1, 3, 5):
        channel = int(color[offset : offset + 2], 16) / 255
        linear = (
            channel / 12.92
            if channel <= 0.04045
            else ((channel + 0.055) / 1.055) ** 2.4
        )
        factor.append(linear)
    return [*factor, 1.0]


def bark_tint_factor(color):
    """Convert an sRGB #RRGGBB bark tint to an opaque linear glTF base color."""
    return _tint_factor(color, "bark")


def moss_tint_factor(color):
    """Convert an sRGB #RRGGBB moss tint to an opaque linear glTF base color."""
    return _tint_factor(color, "moss")


def bind_vegetation_materials(mesh, *surfaces, bark_tint=None, moss_tint=None):
    """Bind stock surfaces on existing UV-authored geometry."""
    surfaces = surfaces or (BARK_SURFACE, LEAF_SURFACE)
    bark_normals = {
        BARK_SURFACE: BARK_NORMAL,
        NATURAL_BARK_SURFACE: NATURAL_BARK_NORMAL,
    }
    if bark_tint is not None and bark_normals.keys().isdisjoint(surfaces):
        raise ValueError(
            "bark tint requires the ridged-bark or natural-oak-bark surface"
        )
    if moss_tint is not None and MOSS_SURFACE not in surfaces:
        raise ValueError("moss tint requires the moss-mat surface")
    bark_factor = bark_tint_factor(bark_tint) if bark_tint is not None else None
    moss_factor = moss_tint_factor(moss_tint) if moss_tint is not None else None
    for surface in dict.fromkeys(surfaces):
        is_moss = surface == MOSS_SURFACE
        normal = MOSS_NORMAL if is_moss else bark_normals.get(surface)
        if normal is None and surface not in (
            LEAF_SURFACE,
            LEAF_TISSUE_SURFACE,
            MEADOW_BLADE,
            IVY_COLOR,
            IVY_NEUTRAL,
        ):
            raise ValueError(f"Unknown vegetation surface: {surface}")
        if surface in mesh.materials:
            continue
        masked = surface == LEAF_SURFACE
        color_texture = surface
        roughness = 0.92 if surface in bark_normals else 0.80
        if is_moss:
            color_texture = MOSS_NEUTRAL if moss_factor is not None else MOSS_COLOR
            roughness = MOSS_ROUGHNESS
        material = {
            "name": surface,
            "doubleSided": normal is None,
            "pbrMetallicRoughness": {
                "baseColorTexture": {
                    "index": mesh.embed_png(
                        MATERIAL_DIR / f"{color_texture}.png",
                        repeat=surface
                        not in (LEAF_SURFACE, MEADOW_BLADE, IVY_COLOR, IVY_NEUTRAL),
                    )
                },
                "metallicFactor": 0,
                "roughnessFactor": roughness,
            },
        }
        if masked:
            material.update(alphaMode="MASK", alphaCutoff=0.5)
        if surface in bark_normals:
            factor = bark_factor
            if factor is None:
                factor = (
                    bark_tint_factor(DEFAULT_BARK_TINT)
                    if surface == BARK_SURFACE
                    else [1.0, 1.0, 1.0, 1.0]
                )
            material["pbrMetallicRoughness"]["baseColorFactor"] = factor
        if is_moss and moss_factor is not None:
            material["pbrMetallicRoughness"]["baseColorFactor"] = moss_factor
        if normal is not None:
            material["normalTexture"] = {
                "index": mesh.embed_png(MATERIAL_DIR / f"{normal}.png", repeat=True),
                "scale": MOSS_NORMAL_SCALE if is_moss else BARK_NORMAL_SCALE,
            }
        mesh.materials[surface] = material


def leaf_tile(index):
    """Return the glTF UV bounds of a spray atlas tile in top-down row order."""
    if index not in range(4):
        raise ValueError("The spray atlas has four tiles.")
    row, column = divmod(index, 2)
    return column * 0.5, row * 0.5, (column + 1) * 0.5, (row + 1) * 0.5
