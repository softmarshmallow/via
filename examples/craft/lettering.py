"""Original pen strokes for the camera dial and the typewriter's keys."""

from itertools import pairwise
from math import cos, sin

import numpy as np
from _sdk import craft
from shapes import Part

# Draw the inlaid legends as short strokes. Each pair of digits is a pen station.
LETTERS = {
    "0": "103041443515040110",
    "1": "142520 1030",
    "2": "0415354443020040",
    "3": "053544433342413000",
    "4": "150242 3530",
    "5": "4505033342413000",
    "6": "4535150401103041423303",
    "7": "054520",
    "8": "13334435150413334230100113",
    "9": "10304144351504031242",
    "A": "000415354440 0242",
    "B": "000535444333033342413000",
    "C": "451504011040",
    "D": "00052544412000",
    "E": "45050040 0333",
    "F": "450500 0333",
    "G": "4515040110404222",
    "H": "0500 4540 0343",
    "I": "0545 2520 0040",
    "J": "0545411001",
    "K": "0500 0245 1340",
    "L": "050040",
    "M": "0005224540",
    "N": "00054045",
    "O": "103041443515040110",
    "P": "00053544433202",
    "Q": "103041443515040110 2240",
    "R": "00053544433202 2240",
    "S": "451504031332413000",
    "T": "0545 2520",
    "U": "050110304145",
    "V": "052045",
    "W": "0500234045",
    "X": "0540 0045",
    "Y": "052345 2320",
    "Z": "05450040",
    "+": "032343 2521",
    "-": "0343",
    "/": "0045",
    "=": "0444 0242",
    ":": "2423 2120",
}


def letter(glyph):
    """Unite strokes on the five-unit grid before bending the inscription."""
    corners = []
    for line in LETTERS[glyph].split():
        run = np.array(list(line), float).reshape(-1, 2) - [2, 2.5]
        for p, q in pairwise(run):
            v = (q - p) / np.linalg.norm(q - p) * 0.38
            w = np.array([-v[1], v[0]])
            corners.extend((p - v - w, q + v - w, q + v + w, p - v + w))
    strokes = [list(range(j, j + 4)) for j in range(0, len(corners), 4)]
    # Square pen ends on "8", "B" and "Y" must meet exactly. Draw in
    # ten-thousandths of a grid unit before splitting the intersections.
    scale = 10_000
    cuts = np.rint(np.array(corners) * scale)
    corners, cells, ink = craft.shapes.triangulate(cuts, strokes, split=True)
    # Each cell belongs to zero or more strokes. Keep the ink only once.
    inside = [cell for cell, owner in zip(cells, ink, strict=True) if owner]
    return np.array(corners) / scale, np.array(inside)


def legend(name, text, at, size, finish="cream", radius=None):
    """Flat enamel strokes or a circular inscription centred on the top of a bezel."""
    corners, faces = [], []
    for i, glyph in enumerate(text):
        if glyph == " ":
            continue
        x = (i - (len(text) - 1) / 2) * 6 * size / 5
        a = -x / radius if radius else 0
        rot = np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
        points, cells = letter(glyph)
        faces.extend(cells + len(corners))
        corners.extend((points * size / 5 + ([0, radius] if radius else [x, 0])) @ rot)
    n = len(corners)
    return Part(
        name,
        finish,
        np.column_stack((corners, np.zeros(n))),
        np.tile([0, 0, 1.0], (n, 1)),
        np.zeros((n, 2)),
        np.array(faces),
        at,
    )
