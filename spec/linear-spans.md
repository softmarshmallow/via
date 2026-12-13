# Linear spans between named mounts

A rail, stay or wire joins two current places. Moving one support refits the members that name it.
The world declares the supports, member identities and openings. The stock asset supplies its own
bearings, appearance and origin. This Via library contract applies the existing **Linear placement**
and **Meeting** archetypes to this case. The fitting and three-point cord described here are our design.
The [town kit](../lib/town/kit.py) continues to lay whole, level bays with fillers and stepped joints.

## A Via world

Include `town`, then give each member a `linear_span` feature. `start` and `end` are place-name
attributes. Their final XYZ values come from the finished worker view and include a model mount's
rotation, scale and rise. The point `at` locates the feature on the plan. The member takes its
endpoints from the two references.

```toml
[feature.east_rail]
kind = "linear_span"
at = [4.25, 5]
start = "a.seat"
end = "b.seat"
stock = "slat"

[feature.east_wire]
kind = "linear_span"
at = [4.25, 5]
start = "a.tip"
end = "b.tip"
sag = 0.25

[step.spans]
when = "export"
worker = true
output = "linear_spans"
command = ["python", "-m", "viasdk", "lib:town/linear_spans.py"]

[step.spans.params.stocks.slat]
asset = "rail"
start = "near"
end = "far"
fit = "axial"
min_length = 1.0
max_length = 4.0
```

The stock references two named mounts in the **asset** frame. For a glTF model these can come from
`mount_near` and `mount_far` nodes. The source stock can occur exclusively in this assembly.
The worker reads the asset's mounts and its loader-facing delivery record through `step.pack`.
It reads the feature's named endpoints through `step.features(..., resolve_names=["start", "end"])`.
Both reads participate in reuse. A declared `gap = true` omits that member and retains its identity.
The caller decides how stations are spaced, where to put a gate and which mounts to join.
For example, a [run](rules.md#5-run-m3) retains its held station IDs; authored place names cannot
address a produced ID such as `fence#r3.seat` ([mount addressing](rules.md#32-what-on-may-name)). Use named
authored posts, named set items or the normalized adapter with an existing producer's resolved
stations. An explicit gap between two named neighbors prevents joining across the opening.

## Fitting

All positions and lengths below use metres, with X east, Y north and Z up.

- **Straight stock.** Project the source `up` perpendicular to the directed line between its
  bearings. Do the same with `world_up` at the target. Both up vectors default to positive Z.
  These give two right-handed orthonormal frames and specify the roll. An up vector parallel to its
  bearing line cannot determine the roll. Supply a transverse direction explicitly for vertical stock.
- **Length.** `axial` scales along the source bearing axis by target length divided by source length.
  The transverse plane keeps its size, angles and handedness. `fixed` permits rotation and translation
  and refuses a length difference greater than 1 nanometre. Optional inclusive `min_length` and
  `max_length` bound the target distance between the two mounts. The defaults are zero and unbounded.
  Coincident source or target bearings are unusable. The near bearing maps to the start mount even
  when it is offset from the model origin.
- **Cord.** An empty stock name selects a static cord. `sag` gives the vertical drop in metres
  below the straight chord at its midpoint. Return the start point, the lowered midpoint and the
  end point. This works across unequal endpoint heights. A zero sag gives a straight line. A
  positive sag needs a horizontal run. The contract represents a piecewise linear centerline.
  Radius, material, smoothing and gameplay behaviour belong to its consumer.
- **Numbers.** The fitting uses a private 50-digit nearest-even decimal context for frame construction
  and square roots. It converts the resulting components to finite binary64 values. A unit up vector
  whose cross product with the unit bearing axis has magnitude below `1e-12` gives a roll diagnostic.
  Failure identifies the member or stock; the CLI replaces the previous output only after a complete fit.

## Portable assembly

Locate exports with `output = "linear_spans"` in `manifest.exports` and read `spans.json` in each
listed folder. The [build contract](build.md#114-export-steps-m6) describes integrity and packaging. The
library format has its own identifier, `via.linear-spans/1`.

| Key | Contents |
| --- | --- |
| `members` | Object keyed by stable member name. Each entry keeps the original `from` and `to` mount names. A consumer can key a reimport override by the member name. |
| `gaps` | Sorted names of the declared spans omitted from `members`. |
| `assets` | In worker exports, the delivery record of each used source asset, in the same representation as the build's assets. Original file paths, digests, transform into the asset frame and collision policy travel with it. The standalone adapter can supply asset bindings independently. |

A stock member adds `"kind": "stock"`, `asset` and `transform`, a **flat row-major 3-by-4** affine
matrix. Multiply an asset-frame point by this matrix to place it in the Via world. For a raw model
the composition is `transform × asset.to_asset × model_point`; apply `to_asset` once. Two
non-axis-aligned local bearings can yield a matrix with nonorthogonal columns. Consumers must preserve
the full transform or use an equivalent hierarchy. A cord adds `"kind": "cord"` and `points`, an
array of three Via XYZ positions. A game selects its renderer, materials, hit rules and animation.

A build-time tool can use the same calculation from already resolved mounts. Put Via's `lib` on
the Python import path, then call `from town.linear_spans import fit_assembly`. The normalized input
is also the command-line JSON format:

```json
{
  "mounts": {"a.seat": [3, 5, 11], "b.seat": [5.5, 5, 11.4]},
  "stocks": {"slat": {"asset": "rail", "start": [0.25, 0, 0.06], "end": [2.75, 0, 0.06], "fit": "axial"}},
  "spans": {"east_rail": {"from": "a.seat", "to": "b.seat", "stock": "slat"}},
  "gaps": []
}
```

Use `python3 lib/town/linear_spans.py recipe.json -o spans.json`. With
`--features BUILD/features.json`, the CLI can fill the `mounts` map from the same resolved
`linear_span.start` and `linear_span.end` references. Conflicting positions for the same mount fail.
For cord inputs write `"sag": 0.25` in place of the stock key. All names are nonempty, opaque strings.
A normalized caller owns the names and the source of its resolved points. The native worker uses Via
feature names and model mounts. Stable member names survive inserting a different pair of supports.

## Conformance

The [linear spans example](../examples/linear-spans/README.md) fits a genuine source model with
off-centre bearings and a gate on a four-post run. It changes just one support, just the wire sag,
and just the opening, and refuses an infeasible fixed-length rail. Its checker reads the delivered
coordinates, independently measures both bearings and the transverse section, and checks warm bytes. A parent fixture places the child at a new origin with a quarter turn and a
2 m lift; the same export step in the parent reads its scoped mount names, positions and pack roots.
