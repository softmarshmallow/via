# Timber trestle

A timber beam sits on two square posts with a 1,000 mm clear opening between
them. The prepared bed is the graph's fixed root. Its footprint is
X −140 to 2,060 mm, Y −150 to 330 mm, with its top at Z 0. The recipe assumes
the bed itself is already supported.

In [trestle.py](trestle.py), each post checks its foot against the bed. The
beam requires a separate 180 × 180 mm bearing at each end. The open centre and
the short beam ends sit outside these required regions. Each region requires
full sampled coverage on a 15 mm grid, zero sampled overhang and contact within
2 mm of a flush fit. The graph checks the closed triangles that the OBJ export
uses. These measurements cover geometric contact and continuity to the bed.

From the Via checkout root, with the configured Python interpreter on your path:

```sh
mkdir -p runs
PYTHONPATH=lib python3 examples/masonry/trestle/trestle.py --obj runs/trestle.obj
PYTHONPATH=lib python3 -m unittest discover -s examples/masonry/trestle
```

Open the OBJ in a model viewer or import it into Blender with Y up and −Z
forward. The OBJ uses metres and keeps the bed, posts and beam as named objects.

## Edit the fit

Pass these flags to `trestle.py`. The command prints each bearing's result and
exits with status 1 for a failed check or a contradictory fixed fit. `--obj`
writes geometry after all bearings pass.

| Flags | Outcome |
| --- | --- |
| `--width-mm 1450` | Derives a new right post position and beam length. The bed and left post retain their geometry. |
| `--width-mm 1450 --fixed-right` | Reports that the requested right seat starts at X 1,630 mm while the fixed post starts at X 1,180 mm. |
| `--remove-right` | Fails the beam's right seat while the left seat passes. |
| `--move-right-mm 90` | Seats half the beam's right bearing on the displaced post. The right seat fails and the post's foot passes. |
| `--lift-mm 80` | Raises the beam and posts together. The feet are 80 mm above the fixed bed, so neither beam seat reaches the root. |
| `--width-mm 1900` | Places the derived right post beyond the bed. The right foot and beam seat fail. |

See [Measuring support before export](../../../spec/masonry.md#8-measuring-support-before-export)
for the graph's sampling and root rules.
