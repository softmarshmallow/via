"""Bindings to the original drawings in finishes/. No texture processing at build time."""

from pathlib import Path

PAINT = {
    # sRGB tint, metallic, roughness, map set
    "brass": ("D9A861", 0.93, 0.49, "turned"),
    "honey": ("FFD38B", 0.94, 0.355, "turned"),
    "bronze": ("986039", 0.88, 0.47, "turned"),
    "iron": ("33383D", 0.8, 0.42, "turned"),
    "blue": ("123C3B", 0.48, 0.41, "turned"),
    "ink": ("101D23", 0.26, 0.43, "turned"),
    "wine": ("AC2016", 0.21, 0.4, "turned"),
    "ocean": ("116366", 0.32, 0.36, "turned"),
    "wood": ("CFBDB2", 0.03, 0.62, "walnut"),
    "ebony": ("594D43", 0.08, 0.4, "walnut"),
    "knurl": ("F9C472", 0.9, 0.48, "grip"),
    "label": ("FFFFFF", 0.2, 0.56, "cinder"),
    "glaze": ("FFFFFF", 0.24, 0.36, "glaze"),
    # Meridian
    "nickel": ("CCD1C9", 0.92, 0.41, "turned"),
    "red": ("C5361C", 0.29, 0.33, "turned"),
    "ivory": ("FFFFFF", 0.12, 0.53, "scale"),
    "badge": ("FFFFFF", 0.26, 0.62, "cartouche"),
    "table": ("FFFFFF", 0.31, 0.53, "reverse"),
    "lens": ("103049", 0.70, 0.078, None),
    "iris": ("061520", 0.18, 0.16, None),
    "bone": ("E7D2A5", 0.17, 0.4, "turned"),
    # Rush
    "jade": ("225550", 0.11, 0.65, "turned"),
    "reed": ("FFDF9E", 0.05, 0.72, "turned"),
    "toast": ("C18146", 0.04, 0.74, "turned"),
    "stripe": ("FFFFFF", 0.11, 0.53, "tiny-ties"),
}


def material(name, level, texture, palette=None):
    # A drawing can bind its own colours without changing other drawings.
    entry = palette[name] if palette and name in palette else PAINT[name]
    tint, metal, rough, maps = entry[:4]
    alpha = entry[4] if len(entry) == 5 else 1.0
    if level == "play" and maps and maps != "tiny-ties":
        maps = "half-" + maps
    if level == "far":
        if maps == "walnut":
            tint = "743B20" if name == "wood" else "29150D"
        if maps == "turned":
            tint = "".join(f"{round(int(tint[i : i + 2], 16) * 0.898):02X}" for i in (0, 2, 4))
        rough *= 0.82
    color = [(int(tint[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    props = {"baseColorFactor": color + [alpha], "metallicFactor": metal, "roughnessFactor": rough}
    row = {"name": name, "pbrMetallicRoughness": props}
    if alpha < 1:
        row["alphaMode"] = "BLEND"
    if maps == "tiny-ties":
        props["baseColorTexture"] = texture(maps)
    elif maps and level != "far":
        props["baseColorTexture"] = texture(maps)
        props["metallicRoughnessTexture"] = texture(maps + "-r")
        row["normalTexture"] = dict(**texture(maps + "-n"), scale=0.55 if maps.endswith("turned") else 0.8)
    elif maps in ("glaze", "cinder"):
        props["baseColorTexture"] = texture("tiny-" + maps)
    return row


def png(name):
    return Path(__file__).with_name("finishes").joinpath(name + ".png").read_bytes()
