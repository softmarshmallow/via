"""Selected offline placements, Appearance §6. No world or generator is modified here."""

from dataclasses import dataclass
from math import cos, radians, sin
from typing import Mapping

from .geometry import scalar, vector


def asset_mm(model_point_m, to_asset):
    """Apply the checked model-to-asset matrix, including its pivot and model scale."""
    v = (*vector(model_point_m, 3, "model_point_m"), 1)
    matrix = vector(to_asset, 12, "to_asset")
    return tuple(1000 * sum(matrix[i+j]*v[j] for j in range(4)) for i in (0, 4, 8))


@dataclass(frozen=True, slots=True, kw_only=True)
class Pose:
    """One checked instance. Its Z already includes sink."""

    xy_mm: tuple
    z_m: float
    face_mdeg: int
    scale: float

    def __post_init__(self):
        xy = vector(self.xy_mm, 2, "xy_mm")
        if (any(value.denominator != 1 for value in xy) or type(self.face_mdeg) is not int
                or not 0 <= self.face_mdeg < 360000 or scalar(self.scale, "scale") <= 0):
            raise ValueError("Check the plan coordinates, facing and positive instance scale.")
        scalar(self.z_m, "z_m")
        object.__setattr__(self, "xy_mm", tuple(map(int, xy)))

    def world_mm(self, point_mm):
        """Place an asset point. Keep exact quarter turns and clockwise facing."""
        x, y, z = (scalar(self.scale, "scale")*v for v in vector(point_mm, 3, "asset_point_mm"))
        quarter, rest = divmod(self.face_mdeg, 90000)
        if rest:
            angle = radians(self.face_mdeg / 1000)
            c, s = cos(angle), sin(angle)
        else:
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[quarter]
        return (self.xy_mm[0]+c*x+s*y, self.xy_mm[1]-s*x+c*y, 1000*scalar(self.z_m, "z_m")+z)


@dataclass(frozen=True, slots=True)
class Binding:
    """Compatibility of self-contained models, in detail order, with declared asset facts."""

    models: tuple[bytes, ...]
    game_identity: str
    collision: str
    facts: bytes = b""

    def __post_init__(self):
        if (not isinstance(self.models, tuple) or not self.models
                or any(not isinstance(data, bytes) or not data for data in self.models)
                or not isinstance(self.game_identity, str) or not self.game_identity.strip()
                or self.collision not in ("none", "box", "hull", "mesh") or not isinstance(self.facts, bytes)):
            raise ValueError("Give the complete ordered models, game identity, collision and asset facts.")


def share(offers: Mapping[str, tuple[str, Binding]]) -> dict[str, str]:
    """Choose the first compatible asset in declared priority order. Offer ordinary copies first.

    Each key is a full placement name. Keep history and grants with that
    name. Only the delivery can be shared, never authority to assign it.
    """
    seen, assets, assigned = {}, {}, {}
    for name, (preferred, binding) in offers.items():
        if not name or not preferred or not isinstance(binding, Binding):
            raise ValueError("Give a placement name, a proposed asset and a complete binding.")
        if assets.setdefault(preferred, binding) != binding:
            raise ValueError(f"Conflicting deliveries for {preferred}.")
        assigned[name] = seen.setdefault(binding, preferred)
    return assigned


@dataclass(frozen=True, slots=True)
class Instance:
    """One row for comparison. Keep all geometry facts and every bound content digest."""

    asset: str
    pose: Pose
    tint: float
    facts: str
    contents: tuple[str, ...]


def differences(intended: Mapping[str, Instance], actual: Mapping[str, Instance]) -> dict[str, str]:
    """Compare the intended assignment with a separately checked candidate, by full name."""
    issues = {}
    for name in sorted(set(intended) | set(actual)):
        before, after = intended.get(name), actual.get(name)
        if before is None:
            issues[name] = "unexpected_instance"
        elif after is None:
            issues[name] = "missing_instance"
        elif before.pose != after.pose or before.tint != after.tint:
            issues[name] = "placement_changed"
        elif before.asset != after.asset:
            issues[name] = "wrong_assignment"
        elif before.facts != after.facts:
            issues[name] = "changed_facts"
        elif before.contents != after.contents:
            issues[name] = "changed_binding"
    return issues
