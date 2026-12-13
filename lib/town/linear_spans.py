"""Fit authored stock or a static cord between named world mounts (spec/linear-spans.md)."""

import argparse
import json
import math
import os
from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext
from pathlib import Path
from tempfile import NamedTemporaryFile

FORMAT = "via.linear-spans/1"
UP = (0, 0, 1)
FIT_CONTEXT = Context(prec=50, rounding=ROUND_HALF_EVEN)


class FitError(ValueError):
    """The authored data cannot produce the requested placement."""


def _record(value, where, required=(), optional=()):
    if not isinstance(value, dict):
        raise FitError(f"{where}: expected an object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise FitError(f"{where}: missing {sorted(missing)}, unknown {sorted(extra)}")
    return value


def _name(value, where):
    if not isinstance(value, str) or not value.strip():
        raise FitError(f"{where}: expected a nonempty name")
    return value


def _table(value, where):
    if not isinstance(value, dict):
        raise FitError(f"{where}: expected an object keyed by name")
    for key in value:
        _name(key, where)
    return value


def _number(value, where):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            if math.isfinite(value):
                return float(value)
        except OverflowError:
            pass
    raise FitError(f"{where}: expected a finite number")


def _point(value, where):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise FitError(f"{where}: expected an [x, y, z] point in metres")
    return tuple(_number(v, where) for v in value)


def _diff(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _length(v):
    return _dot(v, v).sqrt()


def _dpoint(value, where):
    return tuple(Decimal(str(x)) for x in _point(value, where))


def _unit(v, where):
    length = _length(v)
    if length == 0:
        raise FitError(f"{where}: expected a finite, nonzero direction")
    return tuple(x / length for x in v)


def _frame(direction, up, where):
    axial = _unit(direction, where)
    side = _cross(_unit(up, f"{where} up"), axial)
    if _length(side) < Decimal("1e-12"):
        raise FitError(f"{where}: up is parallel to the stock axis; specify a transverse up")
    transverse = _unit(side, where)
    return axial, transverse, _cross(axial, transverse)


def _stock(stock, where):
    _record(
        stock, where, ("asset", "start", "end", "fit"), ("up", "world_up", "min_length", "max_length")
    )
    asset = _name(stock["asset"], f"{where}.asset")
    start = _dpoint(stock["start"], f"{where}.start")
    axis = _diff(_dpoint(stock["end"], f"{where}.end"), start)
    source = _frame(axis, _dpoint(stock.get("up", UP), f"{where}.up"), where)
    world_up = _dpoint(stock.get("world_up", UP), f"{where}.world_up")
    if stock["fit"] not in ("axial", "fixed"):
        raise FitError(f"{where}.fit: choose axial or fixed")
    lower = _number(stock.get("min_length", 0), f"{where}.min_length")
    upper = _number(stock["max_length"], f"{where}.max_length") if "max_length" in stock else math.inf
    if not 0 <= lower <= upper:
        raise FitError(f"{where}: require 0 <= min_length <= max_length")
    return asset, start, source, _length(axis), world_up, stock["fit"], lower, upper


def _fixed_difference(metres):
    """Display a positive difference above the 1 nm tolerance at a useful resolution."""
    if metres >= Decimal("0.001"):
        return f"{metres * 1000:.2f} mm"
    if metres >= Decimal("1e-6"):
        return f"{metres * 1_000_000:.2f} µm"
    nm = metres * 1_000_000_000
    return "just over 1 nm" if round(nm, 2) == 1 else f"{nm:.2f} nm"


def _place(stock, a, b, where):
    asset, pivot_to_start, source, original, up, fit, lower, upper = stock
    axis = _diff(b, a)
    target = _frame(axis, up, where)
    wanted = _length(axis)
    if not Decimal(str(lower)) <= wanted <= Decimal(str(upper)):
        raise FitError(f"{where}: required length {wanted:g} m falls outside [{lower:g}, {upper:g}] m")
    if fit == "fixed" and abs(wanted - original) > Decimal("1e-9"):
        direction = "short" if original < wanted else "long"
        difference = _fixed_difference(abs(wanted - original))
        raise FitError(
            f"{where}: fixed stock {asset!r} is {original:.3f} m; "
            f"mounts require {wanted:.3f} m ({direction} by {difference})"
        )
    scale = wanted / original if fit == "axial" else 1
    # Transform in the stock's own bearing frame, independent of the file pivot or model axes.
    transform = []
    for i in range(3):
        row = [
            target[0][i] * scale * source[0][j]
            + target[1][i] * source[1][j]
            + target[2][i] * source[2][j]
            for j in range(3)
        ]
        transform.extend((*row, a[i] - _dot(row, pivot_to_start)))
    transform = [float(v) if v else 0.0 for v in transform]
    if not all(math.isfinite(v) for v in transform):
        raise FitError(f"{where}: fitted transform exceeds numeric range")
    return {"kind": "stock", "asset": asset, "transform": transform}


def _mount(mounts, ref, where):
    name = _name(ref, where)
    if name not in mounts:
        raise FitError(f"{where}: unknown mount {name!r}")
    return mounts[name]


def fit_assembly(recipe):
    """Return portable assembly data from named Via-frame points and local stock bearings, in metres."""
    with localcontext(FIT_CONTEXT):
        return _fit_assembly(recipe)


def _fit_assembly(recipe):
    _record(recipe, "recipe", ("mounts", "spans"), ("stocks", "gaps"))
    mounts = {k: _dpoint(v, f"mount {k}") for k, v in _table(recipe["mounts"], "mounts").items()}
    stocks = {k: _stock(v, f"stock {k}") for k, v in _table(recipe.get("stocks", {}), "stocks").items()}
    spans = _table(recipe["spans"], "spans")
    gaps = recipe.get("gaps", [])
    if not isinstance(gaps, list):
        raise FitError("gaps: expected a list of declared span names")
    for name in gaps:
        if _name(name, "gaps") not in spans:
            raise FitError(f"gaps: unknown span {name!r}")
    omitted = set(gaps)
    if len(omitted) != len(gaps):
        raise FitError("gaps: a span was omitted twice")

    members = {}
    for name, span in sorted(spans.items()):
        where = f"span {name}"
        _record(span, where, ("from", "to"), ("stock", "sag"))
        a = _mount(mounts, span["from"], where)
        b = _mount(mounts, span["to"], where)
        if ("stock" in span) == ("sag" in span):
            raise FitError(f"{where}: supply exactly one of stock or sag")
        if "stock" in span:
            stock = _name(span["stock"], where)
            if stock not in stocks:
                raise FitError(f"{where}: unknown stock {stock!r}")
            if name in omitted:
                continue
            member = _place(stocks[stock], a, b, where)
        else:
            sag = _number(span["sag"], f"{where}.sag")
            if sag < 0:
                raise FitError(f"{where}: sag must be nonnegative metres")
            if name in omitted:
                continue
            if a == b or (a[:2] == b[:2] and sag > 0):
                raise FitError(f"{where}: cord requires distinct mounts and horizontal run for sag")
            middle = [(x + y) / 2 for x, y in zip(a, b)]
            middle[2] -= Decimal(str(sag))
            if not math.isfinite(middle[2]):
                raise FitError(f"{where}: sag exceeds numeric range")
            member = {"kind": "cord", "points": [list(map(float, p)) for p in (a, middle, b)]}
        members[name] = {"from": span["from"], "to": span["to"], **member}
    return {"format": FORMAT, "members": members, "gaps": sorted(omitted)}


def _add_mount(mounts, name, at):
    point = _point(at, f"mount {name}")
    if name in mounts and _point(mounts[name], f"mount {name}") != point:
        raise FitError(f"mount {name}: conflicting resolved positions")
    mounts[name] = point


def with_feature_mounts(recipe, features):
    """Read the resolved name attributes in a finished Via features.json, joining by place name."""
    mounts = dict(_table(recipe.get("mounts", {}), "mounts"))
    wanted = {span[k] for span in recipe["spans"].values() for k in ("from", "to")}
    for feature in features["features"]:
        if feature["kind"] != "linear_span":
            continue
        for key in ("start", "end"):
            value = feature["attrs"][key]
            if value["name"] in wanted:
                _add_mount(mounts, value["name"], value["at"])
    return {**recipe, "mounts": mounts}


def _json(document):
    return (
        json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )


def _write(path, document):
    # A failed fit or interrupted write leaves the previous receipt usable.
    path = Path(path)
    content = _json(document)
    temp = None
    try:
        with NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
        ) as output:
            temp = Path(output.name)
            output.write(content)
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _step_stocks(step, used):
    definitions = _table(step.params.get("stocks", {}), "stocks")
    missing = used - definitions.keys()
    if missing:
        raise FitError(f"no source stock declared for {sorted(missing)}")
    assets = set()
    for key in sorted(used):
        spec = _record(
            definitions[key],
            f"stock {key}",
            ("asset", "start", "end", "fit"),
            ("up", "world_up", "min_length", "max_length"),
        )
        assets.add(_name(spec["asset"], f"stock {key}.asset"))
    if not assets:
        return {}, {}
    rows = step.pack(sorted(assets), columns=["mounts", "delivery"])
    pack_mounts, delivery = {}, {}
    for i, asset in enumerate(rows["id"]):
        pack_mounts[asset] = json.loads(rows["mounts"][i])
        delivery[asset] = json.loads(rows["delivery"][i])
    stocks = {}
    for key in sorted(used):
        stock = dict(definitions[key])
        asset = stock["asset"]
        for end in ("start", "end"):
            ref = _name(stock[end], f"stock {key}.{end}")
            mount = pack_mounts.get(asset, {}).get(ref)
            if mount is None:
                raise FitError(f"stock {key}: asset {asset!r} has no source mount {ref!r}")
            x, y = mount["at"]
            stock[end] = [x / 1000, y / 1000, mount.get("rise", 0) / 1000]
        stocks[key] = stock
    return stocks, delivery


def _step_assembly(step):
    _record(step.params, "step parameters", optional=("stocks",))
    rows = step.features(
        "kind:linear_span",
        columns=["start", "end", "stock", "sag", "gap"],
        resolve_names=["start", "end"],
    )
    spans, mounts, gaps = {}, {}, []
    for i, name in enumerate(rows["name"]):
        span = {}
        for ref, target in (("start", "from"), ("end", "to")):
            mount = rows[ref][i]
            if not rows[f"{ref}.z?"][i]:
                raise FitError(f"span {name}: mount {mount!r} has no resolved height")
            at = (
                int(rows[f"{ref}.x"][i]) / 1000,
                int(rows[f"{ref}.y"][i]) / 1000,
                float(rows[f"{ref}.z"][i]),
            )
            _add_mount(mounts, mount, at)
            span[target] = mount
        sag = float(rows["sag"][i])
        stock = rows["stock"][i]
        if stock:
            if sag != 0:
                raise FitError(f"span {name}: straight stock and cord sag cannot be combined")
            span["stock"] = stock
        else:
            span["sag"] = sag
        spans[name] = span
        if rows["gap"][i]:
            gaps.append(name)
    used = {s["stock"] for s in spans.values() if "stock" in s}
    stocks, delivery = _step_stocks(step, used)
    result = fit_assembly({"spans": spans, "mounts": mounts, "stocks": stocks, "gaps": gaps})
    referenced = {m["asset"] for m in result["members"].values() if m["kind"] == "stock"}
    result["assets"] = {key: delivery[key] for key in sorted(referenced)}
    return result


def export(step):
    """Via worker entry point. All authored data comes from traced step and pack reads."""
    try:
        result = _step_assembly(step)
    except ValueError as error:
        step.error(
            "fit",
            f"step.{step.id}",
            str(error),
            "Check the named bearings, fit policy, and mount positions.",
            explain="The declared stock or cord must fit its two current mounts.",
        )
        return
    _write(Path(step.out.folder) / "spans.json", result)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument(
        "--features", type=Path, help="read named mount coordinates from built features.json"
    )
    parser.add_argument("-o", "--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        recipe = json.loads(args.recipe.read_text(encoding="utf-8"))
        if args.features:
            recipe = with_feature_mounts(recipe, json.loads(args.features.read_text(encoding="utf-8")))
        _write(args.out, fit_assembly(recipe))
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"linear-spans: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
