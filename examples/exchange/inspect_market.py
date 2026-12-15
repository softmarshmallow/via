"""Independent of construction. Compare the market brief with bound axial boxes."""

from itertools import pairwise

# Owner's south elevation, independent of both kit and rendering.
PANE = (6500, 4000, 7500, 5200)


def runs(cells):
    merged = []
    for left, right in cells:
        if merged and merged[-1][1] >= left:
            merged[-1][1] = max(merged[-1][1], right)
        else:
            merged.append([left, right])
    return merged


def rim(p, stock):
    """Sweep the south edge at the gallery level, even with no rail stock."""
    x, y, _, end, _, z = stock["gallery"]["bounds"]
    a = p["mouth"]
    b = a + 1000
    roles = ("visible", "body", "hand")
    gaps = {role: [] for role in roles}
    required = {role: [] for role in roles}
    cuts = {x, end, a, b}
    for part in stock.values():
        cuts.update(t for t in part["bounds"][::3] if x < t < end)
    joined = []
    for l, r in pairwise(sorted(cuts)):
        if a <= l and r <= b:
            continue
        present = set()
        for part in stock.values():
            i, j, k, u, v, w = part["bounds"]
            if i > l or u < r:
                continue
            if j < y and v == y and w == z and part["body"] and part["mesh"]:
                joined.append([l, r])
                break
            if j <= y <= v:
                if part["body"] and k <= z + 100 and w >= z + 900:
                    present.add("body")
                if part["mesh"] and k <= z + 960 < w:
                    present.add("visible")
                    if part.get("grip"):
                        present.add("hand")
        else:
            for role in roles:
                if role == "hand" and p["hand_end"] and l >= b:
                    continue
                required[role].append([l, r])
                if role not in present:
                    gaps[role].append([l, r])
    return {
        "gaps": {k: runs(v) for k, v in gaps.items()},
        "required": {k: runs(v) for k, v in required.items()},
        "joined": runs(joined),
        "mouth": [a, b],
    }


def pane(stock):
    # Partition the projection so two bodies over one patch count only once.
    patches = []
    left, bottom, right, top = PANE
    for key, part in stock.items():
        l, b, z, r, t, u = part["bounds"]
        if key == "tower/pane" or not part["mesh"] or b >= 2360 or t <= 2200:
            continue
        patch = max(left, l), max(bottom, z), min(right, r), min(top, u)
        if patch[0] < patch[2] and patch[1] < patch[3]:
            patches.append((key, patch))
    cuts = [sorted({q for _, rect in patches for q in rect[i::2]}) for i in (0, 1)]
    area = sum(
        (r - l) * (t - b)
        for l, r in pairwise(cuts[0])
        for b, t in pairwise(cuts[1])
        if any(x <= l and r <= u and y <= b and t <= v for _, (x, y, u, v) in patches)
    )
    return area, patches


def complete(part):
    if not isinstance(part, dict) or any(
        type(part.get(k)) is not bool for k in ("mesh", "body")
    ):
        return False
    q = part.get("bounds")
    return (
        isinstance(q, (list, tuple))
        and len(q) == 6
        and all(type(x) is int for x in q)
        and all(a < b for a, b in zip(q, q[3:]))
        and (part["mesh"] or part["body"])
    )


def meeting(p, stock):
    """Two independent declarations, then the actual seat and shared volumes."""
    x, g, h = p["stair"], p["mouth"], p["level"]
    outside = [
        [a, b]
        for a, b in ((x, min(g, x + 1000)), (max(x, g + 1000), x + 1000))
        if a < b
    ]
    failures = []
    for key, target in (
        ("gallery", [0, 0, h - 200, 6000, 2400, h]),
        ("stair/15", [x, -300, 0, x + 1000, 0, h]),
    ):
        part = stock.get(key)
        if not part or not part["body"] or not part["mesh"] or part["bounds"] != target:
            failures.append(key)
    overlap = []
    quay = stock.get("quay")
    if quay:
        for name, step in sorted(stock.items()):
            if name.startswith("stair/"):
                pairs = list(zip(step["bounds"], quay["bounds"]))
                low = [max(a, b) for a, b in pairs[:3]]
                high = [min(a, b) for a, b in pairs[3:]]
                if all(a < b for a, b in zip(low, high)):
                    overlap.append([name, "quay", low + high])
    return dict(
        outside_mouth=outside,
        support="failed" if failures else "clear",
        bad_seats=failures,
        intersections=overlap,
    )


def examine(p, stock):
    if (
        not isinstance(stock, dict)
        or "gallery" not in stock
        or not all(map(complete, stock.values()))
    ):
        return {
            "state": "unknown",
            "reason": "Supply the bound gallery and kit inventory",
        }
    result = rim(p, stock)
    joint = meeting(p, stock)
    area, patches = pane(stock)
    role = p["pane"]
    status = {
        "blind": "exempt",
        "observe": "review",
        "clear": "failed" if area else "clear",
        "cut": "failed" if area else "clear",
    }.get(role, "unknown")
    left, bottom, right, top = PANE
    panel = stock.get("tower/pane")
    if panel is None:
        status = "unknown"
    elif role in ("clear", "cut") and (
        not panel["mesh"] or panel["bounds"] != [left, 2360, bottom, right, 2400, top]
    ):
        status = "failed"
    h, d = p["level"], p["door"]
    missing = []
    if p["scope"] in ("shop", "upper"):
        z = 0 if p["scope"] == "shop" else h
        floor = stock.get("shop/floor")
        if (
            not floor
            or not floor["body"]
            or not floor["mesh"]
            or floor["bounds"] != [0, 2400, z - 200, 6000, 5500, z]
        ):
            missing.append("shop/floor")
    apron = []
    entry = []
    foot = stock.get("stair/15")
    for key, item in sorted(stock.items()):
        l, b, z, r, t, u = item["bounds"]
        if (
            max(d - 600, l) < min(d + 600, r)
            and max(b, 0) < min(2400, t)
            and max(z, 0) < min(2100, u)
        ):
            apron.append(key)
        if foot:
            f = foot["bounds"]
            if (
                max(0, b) < min(1200, t)
                and max(z, h) < min(u, h + 2100)
                and max(f[0], l) < min(f[3], r)
            ):
                entry.append([max(f[0], l), min(f[3], r)])
    if joint["bad_seats"]:
        missing.append("stair/15 → gallery")
    state = "clear"
    if status == "unknown":
        state = "unknown"
    edge = (
        ("failed" if any(result["gaps"].values()) else "clear")
        if p["protection"]
        else "review"
    )
    if (
        missing
        or apron
        or entry
        or joint["outside_mouth"]
        or joint["intersections"]
        or status == "failed"
        or edge == "failed"
    ):
        state = "failed"
    return dict(
        result,
        **joint,
        state=state,
        edge=edge,
        pane=status,
        patches=patches,
        covered_mm2=area,
        exposed_mm2=(right - left) * (top - bottom) - area
        if status != "unknown"
        else None,
        strip=(p["strip"] or "review") if p["stair"] else "flush",
        apron=apron,
        missing=missing,
        arrival=runs(sorted(set(map(tuple, entry)))),
    )
