# Meadow by the path

Walk a 32 m square meadow past a mossy boulder. Soil, tufts and the distant turf show different scales of detail. The turf and blades share one broad pigment field, so a patch of yellow-green survives as the individual blades get smaller.

![Meadow beside the footpath](../../../../docs/reports/vegetation-meadow.jpg)

From the Via root, with Godot 4 available, run

```sh
python3 examples/vegetation/moss_wall_native/run.py res://meadow/review.tscn
```

Use the arrow keys to move and drag with the left mouse button to look around. **1** restores the walking view, **2** looks along the verge at blade height, and **3** looks across the clearing. **M** switches between a constant grass tint and the shared pigment field. Seed, lighting, grass placements and path stay fixed. **Esc** exits.

## Assets and fields

The [Via world and field recipe](fields/README.md) supplies three linear channels sampled in metres. Cover controls the probability and size of a tuft. Wear exposes the soil along the footpath. Pigment sets a local grass colour independently of both. The ground and each tuft root sample pigment at the same position. The prepared field is included for immediate playback. Its source can be rebuilt after moving the path or changing a seed.

The [stock blade](../../../../lib/packs/vegetation/materials/README.md#meadow-blade-provenance) is a neutral, opaque base-colour tile with longitudinal veins. A ribbon mesh gives each blade its outline and bend. Hosts can also bind the portable material to their own grass geometry. The [boulder](../README.md#natural-boulder) reuses the stone and moss from the surface study.

## Native review

The Godot example groups deterministic tufts into four-metre cells and selects one of three mesh resolutions by distance. The three tuft variants change tier at staggered distances. Far tufts do not cast shadows, and grass geometry beyond 30 m is culled. Colour on the ground remains visible. The geometry, distances, palette and rendering choices belong to this example. The field recipe can be used by another renderer.

Capture the three fixed views, each with both colour settings, and visible viewport counters at 1600 × 1000:

```sh
python3 examples/vegetation/moss_wall_native/run.py res://meadow/review.tscn -- --capture=/tmp/via-meadow
```

The PNG suffix `flat` selects constant tint and `macro` selects the pigment field. `stats.json` records visible draw calls and primitives for the whole viewport, including ground and stone. Timings depend on the host and are not measured here.
