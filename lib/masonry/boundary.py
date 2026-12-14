"""Partition one explicitly owned opaque finish. See spec/masonry.md §12."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Panel:
    owner: str
    material: str
    bounds_um: tuple[int, int, int, int]

    def __post_init__(self):
        if any(not isinstance(s, str) or not s.strip() for s in (self.owner, self.material)):
            raise ValueError("panel: supply nonempty owner and material names")
        bounds = tuple(self.bounds_um)
        if len(bounds) != 4 or any(type(v) is not int for v in bounds):
            raise ValueError(f"{self.owner}: supply four integer micrometre bounds")
        a, b, c, d = bounds
        if a >= c or b >= d:
            raise ValueError(f"{self.owner}: require increasing u and v bounds")
        object.__setattr__(self, "bounds_um", bounds)

    def triangles_um(self):
        """Two local front-wound triangles on w=0."""
        a, b, c, d = self.bounds_um
        return (((a, b, 0), (c, b, 0), (c, d, 0)),
                ((a, b, 0), (c, d, 0), (a, d, 0)))


def _intersection(first, second):
    a, b, c, d = first
    x, y, u, v = second
    box = max(a, x), max(b, y), min(c, u), min(d, v)
    if box[0] < box[2] and box[1] < box[3]:
        return box
    return None


def _subtract(rect, cover):
    common = _intersection(rect, cover)
    if common is None:
        yield rect
        return
    a, b, c, d = rect
    x, y, u, v = common
    if a < x:
        yield a, b, x, d
    if u < c:
        yield u, b, c, d
    if b < y:
        yield x, b, u, y
    if v < d:
        yield x, v, u, d


def partition(base, covers):
    """Covers own their entire footprint in this one common, permanent draw state."""
    ordered = tuple(sorted(covers, key=lambda p: p.owner))
    residual = [base.bounds_um]
    owners = {base.owner}
    for i, cover in enumerate(ordered):
        if cover.owner in owners:
            raise ValueError(f"{cover.owner}: assign a unique owner to each panel")
        owners.add(cover.owner)
        if _intersection(base.bounds_um, cover.bounds_um) != cover.bounds_um:
            raise ValueError(f"{cover.owner}: outside {base.owner}")
        for other in ordered[:i]:
            if _intersection(other.bounds_um, cover.bounds_um):
                raise ValueError(f"{cover.owner} and {other.owner}: conflicting owners")
        residual = [piece for box in residual for piece in _subtract(box, cover.bounds_um)]
    return tuple(Panel(base.owner, base.material, box) for box in sorted(residual)) + ordered
