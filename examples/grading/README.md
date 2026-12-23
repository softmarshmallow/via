# A court, a climb and a protected street

Raise the court in [world.toml](world.toml) by 48 cm. The road head stays
at 10.8 m. The apron takes the difference over 32 m, across the chunk line
at x = 64. The service road's south shoulder starts at y = 54. The steep
scarp beyond it stays steep.

Use a checkout build with the [land recipe](../../lib/land/kinds.toml)
and the [SDK environment](../../docs/install.md#7-development-and-windows).
The examples use NumPy and Python 3.12. From the checkout root, review the
worker [sections.py](../../lib/ways/sections.py) before trusting it.

```sh
cargo build --locked --release -p via-cli -p via-terrain
export VIA_LIB="$PWD/lib"
via="$PWD/target/release/via"
python="$PWD/sdk/python/.venv/bin/python"
run=$(mktemp -d)
export VIA_CONFIG_DIR="$run/config"
"$via" config program python "$python"
"$via" trust examples/grading/world.toml --yes
"$python" examples/grading/verify.py --via "$via" --out "$run/site"
```

Open `$run/site/sections.csv`. Each station has the centre, two carriageway
edges and two shoulder edges. Heights are in metres. For this straight
section the station is x. The positive offset is north.

| x (m) | At | Base (m) | Raised (m) |
|---:|---|---:|---:|
| 40 | Court | 10.00 | 10.48 |
| 48 | Threshold | 10.00 | 10.48 |
| 54 | End of the court's blend | 10.15 | 10.54 |
| 64 | Chunk line | 10.40 | 10.64 |
| 74 | Start of the road blend | 10.65 | 10.74 |
| 80 | Crown of the fixed road | 10.80 | 10.80 |
| 90 | Road | 11.05 | 11.05 |

The anchored court holds its level. Its six-metre fade overlaps the shaped
apron. At the other end, the apron gives way to a crowned `road_section`.
The grade across the chunk line drops from 0.025 to 0.010 m/m. At x = 80
each edge is 40 mm below the crown and each shoulder 60 mm below it.
The worker checks both roads after all writes. The `intrude` change grows
the court across the protected street and must fail at `feature.service`.
The positive edit changes 4,707 half-metre posts, including 35 on x = 64,
and none at or north of y = 54.

## Choose the owner

- For a strict cross-section use [road_section and its lint](../../spec/authority.md#10-two-heights-and-both-shoulders).
  A section owns its verge and has rounded ends. Check the ground beyond them.
- For a pad at the existing mean or a band about a place, try `pad` or
  `approach`. A band limits the difference from one level. Adjacent samples
  can still be steep.
- For an inclined junction, survey the reference height and two signed
  grades. Give one [grade_join](../../spec/authority.md#11-local-grade-at-a-meeting)
  the shared footprint. Choose a fade that ends before the next protected
  surface. Check the lateral drop, both ends and each other way using it.
  The plane continues through the fade. A wider fade can reach another road.
  To fill only, follow the low portion of a path and set `fill_only = 1`.
- Choose the layer that can see the finished layout. Putting Quay's join
  below street generation moved the contour. In the village the moisture
  step needs the same ground as the water it reads, so the landing lives
  in the hamlet layer. A higher layer changed the wet field in a trial.
- Overlapping shaped effects compose in [authority order](../../spec/authority.md#4-the-order-of-a-fields-entries-r21).
  Reserve anchored ownership for levels which must hold. See the
  [overlap and rejection cases](../../spec/cases/authority/grade_join/case.toml).
  A later writer can change any shaped section. Keep its final check.

## Replay the larger examples

Review the generate and lint steps of the four worlds. In the same shell,
use a fresh output directory for each complete run.

```sh
for name in ford example quay townland; do
    "$via" trust "examples/$name/world.toml" --yes
done
"$python" examples/grading/verify.py --via "$via" --towns --out "$run/all"
"$python" examples/grading/measure.py "$run/all" --towns
```

[verify.py](verify.py) builds the base, applies a named change with the
same store, compares the build ID with a fresh one-thread build, then
restores the original and requires its ID back. Each success goes through
`via check`. To inspect one edit on its own, use the same world file with
`--change grade` (village, Quay or Townland) or `--change raise_site` here.
Drop the flag to restore. Use the same store to exercise the
[formula dependency regression](../../spec/cases/graph/attribute_inputs/case.toml).

[measure.py](measure.py) samples the delivered triangles of these uncut
worlds on the millimetre lattice. For a general world with holes use
`step.terrain_at` in a worker. These are fixture comparisons, with no
universal grade threshold. Peak changes below are absolute height differences
between centre samples one metre apart along the line. At bends the
offset samples move along normals and can be more or less than a metre apart.

| Meeting | Survey window (m) | Base | Graded |
|---|---|---:|---:|
| Village, west lane from deck | 0 to 30 | 0.100 | 0.095 |
| Quay, high street | −25 to +30 | 0.487 | 0.199 |
| Quay, contour street | −25 to +30 | 0.007 | 0.048 |
| Townland, east road from market | 0 to 30 | 0.492 | 0.169 |
| Townland, high street from market | 0 to 30 | 0.324 | 0.150 |
| Townland, quay road from market | 0 to 30 | 0.099 | 0.154 |

**Ford** has a ford. Keep its lane cut-only. The deck case is the
[village](../example/layers/hamlet.toml). Seven metres west of its
footbridge the dip goes from 474 mm to about 3 mm. Repeating the comparison
after moving the beck caught a 0.257 m rise in one metre when a two-way
patch cut the higher bank. Fill only keeps the moved peak below 0.10.

**Quay** uses a [surveyed patch](../quay/layers/town.toml) at
(106.887, 99.917). The crossing street takes some of the slope. The test
checks that both measured polylines still meet at the survey. **Townland**
uses a [market apron](../townland/layers/town.toml). An earlier wider fade
lowered the adjacent contour street by 1.61 m. Check that street's feature
and five strips as well as the three zero-gap meetings at the market.

The centre traces improve at the steep approaches. Steep banks, substantial
crossfall and short steep stretches on outer footways remain. Re-survey
after a layout change. The comparisons cover height posts, instance files,
clearance fields and water depth. A long feature whose heights change can
change chunk digests well outside the earthworks. Travel, vehicle limits
and visual acceptance need their own checks.
