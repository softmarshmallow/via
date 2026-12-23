"""Joint checks shared by the drawings and the mill's own bearing decisions."""

import numpy as np

from _sdk import craft

Joints = craft.Joints
crossings = craft.crossings
geometry = craft.geometry
integer_mm = craft.integer_mm
probe = craft.probe
tree = craft.tree


def inspect(model, receipt, socket):
    from mill import BRIDGE

    parts = dict(geometry(model, receipt))
    arm = tree(parts["arm"])
    lip = tree(parts["lip"])
    ferrule = tree(parts["grip.socket"])
    whole = tree(np.concatenate(list(parts.values())))

    # Probe away from the spindle. Both sides must actually meet the socket plane.
    x, y, z = socket
    for dx, dz in [(4.5, 0), (-4.5, 0), (0, 4.5), (0, -4.5)]:
        seat = probe(arm, ferrule, (x + dx, y - 10, z + dz), (x + dx, y + 10, z + dz))
        if seat is None:
            raise ValueError(f"Restore arm and grip.socket bearing at ({x + dx}, {z + dz}) mm.")
        if max(abs(seat.first.y - y), abs(seat.second.y - y), abs(seat.gap)) > 0.01:
            raise ValueError(f"grip.socket gap {seat.gap:.3f} mm. Seat both faces at {y} mm.")
    gaps = []
    for x in range(60, 66):
        clearance = probe(lip, arm, (x, 160, 0), (x, 240, 0))
        if clearance is None:
            raise ValueError(
                f"Unknown arm clearance at x={x} mm. Restore the lip and bridge or adjust the 160–240 mm probe."
            )
        gaps.append(clearance.gap)
    if min(gaps) < 8.99:
        raise ValueError(f"arm clearance {min(gaps):.2f} mm. Raise the bridge to clear the lip by 9 mm.")
    for x in (46, 70):
        if whole.ray_cast((x, BRIDGE + 8, -90), (0, 0, 1))[0] is not None:
            raise ValueError(f"Blocked crank window at {x} mm. Restore the punched opening.")
    feed = whole.ray_cast((0, 240, 18), (0, -1, 0))[0]
    if feed is None or abs(feed.y - 116) > 0.01:
        raise ValueError("Restore the open feed down to the insert at 116 mm.")
    return round(min(gaps), 3)
