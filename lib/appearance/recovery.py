"""Review one declared relationship and the requested offline outputs (§5).

The authoring host supplies actual matches, stages each eligible output,
checks its bindings and selects only the returned current set. A source
revision must identify the particular stock, part and inputs being edited.
"""

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Give each source, part, relationship and output a name.")
    return value


@dataclass(frozen=True, slots=True)
class Omission:
    """An artist's permission for one exact source, relationship, reason and output."""

    source: str
    relationship: str
    reason: str
    output: str
    action: str = "omit"

    def __post_init__(self):
        for value in (self.source, self.relationship, self.output):
            _name(value)
        if self.reason not in ("missing", "ambiguous") or self.action != "omit":
            raise ValueError("An omission needs a missing or ambiguous relationship.")


@dataclass(frozen=True, slots=True)
class Review:
    source: str
    part: str
    relationship: str
    reason: str | None
    remedy: str | None
    affected: tuple[str, ...]
    status: dict[str, str]
    current: tuple[str, ...]
    held: tuple[str, ...]
    omissions: tuple[Omission, ...]

    @property
    def job(self) -> str:
        return "incomplete" if self.held else "complete"


def review(*, source: str, part: str, relationship: str, matches: int,
           outputs: Iterable[str], affected: Iterable[str], depends: Mapping[str, Iterable[str]],
           verify: Callable[[str], bool], removed: bool = False,
           permission: Omission | None = None) -> Review:
    """Review outputs in prerequisite order. The caller declares direct users in affected.

    Count only explicitly registered locations. Zero matches after deliberate
    removal is resolved. When uncertain, prepare the preview without that mark.
    verify(name) must stage and check the requested output, using the omission
    for an uncertain direct user. Only True releases it. A failed check holds
    all consumers while independent work continues. Never pass an earlier copy.
    """
    for value in (source, part, relationship):
        _name(value)
    if type(matches) is not int or matches < 0 or type(removed) is not bool or (removed and matches):
        raise ValueError("Supply a nonnegative match count, zero for a removed mark.")
    if permission is not None and type(permission) is not Omission:
        raise ValueError("Supply a specific Omission or no permission.")
    names = tuple(_name(name) for name in outputs)
    direct = set(affected)
    parents = {name: tuple(inputs) for name, inputs in depends.items()}
    if not direct or not direct.issubset(names) or not parents.keys() <= set(names):
        raise ValueError("Identify the affected outputs and their consumers in this request.")
    seen = set()
    for name in names:
        if name in seen or not seen.issuperset(parents.get(name, ())):
            raise ValueError("Request each output once, after its prerequisites.")
        seen.add(name)

    reason = None if removed or matches == 1 else ("missing" if not matches else "ambiguous")
    affected_names, current, held, omissions = [], [], [], []
    status = {}
    for name in names:
        inputs = parents.get(name, ())
        if name in direct or any(p in affected_names for p in inputs):
            affected_names.append(name)
        need = Omission(source, relationship, reason, name) if reason and name in direct else None
        if any(p in held for p in inputs):
            status[name] = "dependency"
        elif need and permission != need:
            status[name] = reason
        elif verify(name) is not True:
            status[name] = "invalid_delivery"
        else:
            status[name] = "authorised_omission" if need else "verified"
            if need:
                omissions.append(need)
            current.append(name)
            continue
        held.append(name)
    return Review(source, part, relationship, reason, "locate_or_remove" if reason else None,
                  tuple(affected_names), status, tuple(current), tuple(held), tuple(omissions))
