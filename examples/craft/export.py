"""Apply the gallery's finish choices to the public static writer."""

from _sdk import craft
from finishes import material, png

write_pack = craft.write_pack


def encode(parts, mounts, level, *, palette=None):
    def bind(name, level, texture):
        return material(name, level, texture, palette)

    return craft.encode(parts, mounts, level, material=bind, image=png)
