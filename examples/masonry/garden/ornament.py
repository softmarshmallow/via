"""Two pierced limestone panels, each carved from a single blank.

The horizontal section follows the same closed moulding all the way around
the opening. The silhouette widens into an integral shoe and crown, leaving
a dressed horizontal bed at each end.
"""

from collections import defaultdict
from itertools import pairwise
from math import cos, hypot, pi, sin

_HEIGHT = 0.680
_HALF_WIDTH = 0.404
_BODY_RISE = 0.319
_STATIONS = 192
_LIMESTONE = (0.61, 0.532, 0.405)

# Travel from the outside edge to the opening along one dressed face.
# The first return softens the arris, the wide roll stands proud of the
# face, and the last return rounds over into the throat.
_FACE = (
    (0.000, 0.104),
    (0.025, 0.116),
    (0.066, 0.124),
    (0.118, 0.127),
    (0.184, 0.127),
    (0.238, 0.123),
    (0.293, 0.120),
    (0.349, 0.123),
    (0.401, 0.134),
    (0.457, 0.150),
    (0.518, 0.161),
    (0.576, 0.169),
    (0.633, 0.171),
    (0.690, 0.166),
    (0.748, 0.151),
    (0.801, 0.131),
    (0.844, 0.119),
    (0.886, 0.117),
    (0.923, 0.121),
    (0.961, 0.123),
    (0.986, 0.118),
    (1.000, 0.109),
)
_SECTION = ((0.0, -0.104), *_FACE, *((inset, -depth) for inset, depth in _FACE[:0:-1]))


def _dressed_outline(body, x, rise):
    """Extend the body into its flared crown and shoe along a ray."""
    if abs(rise) < 1e-9:
        return body
    half_height = _HEIGHT / 2
    pad_half_width, flare = (0.057, 0.21) if rise > 0 else (0.117, 0.56)
    limit = half_height / abs(rise)
    shoulder = (pad_half_width + flare * half_height) / (abs(x) + flare * abs(rise))
    pad = min(limit, shoulder)

    # Round the junction of each shoulder and the body in the silhouette.
    blend = 0.075
    rounding = max(0.0, blend - abs(body - pad))
    return min(limit, max(body, pad) + rounding * rounding / (4 * blend))


def _station(angle, variant):
    x, rise = _HALF_WIDTH * cos(angle), _BODY_RISE * sin(angle)
    if variant == "quatrefoil":
        lobe = cos(4 * angle)
        cusp = cos(8 * angle)
        inside = 0.683 + 0.175 * lobe - 0.021 * cusp
        body = 0.875 + 0.120 * lobe - 0.009 * cusp
        petal = 0.0
    else:
        inside = 0.225 / hypot(x, rise)
        # Dress the upper shoulders to follow the pointed arch while keeping
        # the pierced opening circular and the stone broad at its spring.
        body = 0.984 - 0.40 * max(0.0, sin(angle)) * abs(cos(angle))
        petal = 0.006 * cos(8 * angle)

    outside = _dressed_outline(body, x, rise)
    points = []
    for inset, depth in _SECTION:
        radius = outside + inset * (inside - outside)
        # Low relief in the oculus roll catches light in eight petals.
        relief = petal * max(0.0, 1 - abs(inset - 0.60) / 0.23)
        depth = depth + relief if depth > 0 else depth - relief
        height = _HEIGHT / 2 + radius * rise
        points.append((radius * x, depth, max(0.0, min(_HEIGHT, height))))
    return points


def make(mesh, variant):
    """Append the named panel in local metres from the centre of its bottom bed."""
    if variant not in ("quatrefoil", "oculus"):
        raise ValueError(f"Unknown pierced panel {variant!r}")

    stations = [_station(2 * pi * i / _STATIONS, variant) for i in range(_STATIONS)]
    for first, next_station in pairwise((*stations, stations[0])):
        edges = zip(
            pairwise((*first, first[0])),
            pairwise((*next_station, next_station[0])),
        )
        for (a, b), (d, c) in edges:
            mesh.face(_LIMESTONE, (a, b, c, d))


def _profile_edges(triangles, direction):
    edges = set()
    for triangle in triangles:
        points = [(x, z * direction) for x, _, z in triangle]
        for first, second in pairwise((*points, points[0])):
            a, b = sorted((first, second))
            edges.add((*a, *b))
    return edges


def _height_at(edge, x, vertical_end):
    x0, z0, x1, z1 = edge
    if x0 == x1:
        return edge[vertical_end]
    return z0 + (z1 - z0) * (x - x0) / (x1 - x0)


def _profile_gap(insert, host, direction):
    """Find the smallest gap to the host in the chosen vertical direction."""
    edges = _profile_edges(insert, direction)
    host_bins = defaultdict(set)
    for edge in _profile_edges(host, direction):
        bounded = edge, min(edge[1], edge[3])
        for column in range(int(edge[0] // 25), int(edge[2] // 25) + 1):
            host_bins[column].add(bounded)

    gap = float("inf")
    for edge in edges:
        peak = max(edge[1], edge[3])
        nearby = set()
        for column in range(int(edge[0] // 25), int(edge[2] // 25) + 1):
            nearby.update(host_bins.get(column, ()))
        for opposing, floor in nearby:
            if floor - peak >= gap:
                continue
            left = max(edge[0], opposing[0])
            right = min(edge[2], opposing[2])
            if left <= right:
                # Both heights are linear over the shared interval. Only
                # the ends can minimize their difference.
                for x in (left, right):
                    gap = min(gap, _height_at(opposing, x, 1) - _height_at(edge, x, 3))
    return gap


def check_clearance(insert, outer_arch, central_lancet):
    """Verify that the whole insert stays between the emitted stone profiles.

    All triangles are in world millimetres. Project to the wall plane for a
    conservative check that preserves the silhouette at every depth.
    """
    gaps = tuple(
        _profile_gap(insert, host, direction)
        for host, direction in ((central_lancet, -1), (outer_arch, 1))
    )
    for gap, name in zip(gaps, ("central lancet", "outer arch")):
        if gap < -0.002:
            raise ValueError(f"window insert clips the {name} profile by {-gap:.3f} mm")
    return gaps
