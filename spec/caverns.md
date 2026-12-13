# Cave authoring

A cave recipe describes an interior in a local frame. It belongs to the land
authoring library. The output uses ordinary Via features, terrain cuts, pack
assets and instances. The source recipe is an input to the library preparer.
It introduces no new table in the core world format.

## Consumer contract

```toml
[feature.grotto]
kind = "cavern"
on = "approach"
layout = "low_entry_chamber"
```

The host supplies a named place and the base terrain. The four nonblank recipe
lines identify the cave, its kind, its placement and its layout. The normal
case requires no user mesh, outline, generator script or camera. The same
recipe with `layout = "opposed_ledges"` describes a different arrangement.
World setup and the command that prepares the build are accounted for
separately in the [example](../examples/caverns/README.md).

The low entrance opens into a wider, higher space with a raised surface that
can hold a landmark. A player approaching through the throat sees a different
amount of that surface as the overhead rock recedes. The cleft layout puts a
lower route and an elevated shelf at distinct heights, with a ramp as their
walking connection. A camera angle, rock colour or landmark model is not a
definition of either layout.

## Relationships worth preserving

- Resolve placement through the host. Work out the interior and its points in
  the placement's local frame. Translate or turn the placement and the
  authored relationships travel with it.
- The entrance width controls the opening, walking width and both jambs. Derive
  these from the same measurement. The roof opening and its terrain cut have
  one footprint.
- Name surfaces and their connections. Points on different levels can share
  an east/north position. Removing the ramp leaves the upper shelf in place
  and removes that walking connection.
- Mesh openings, reachable floors and collider geometry must reflect the same
  edit. The compiled surfaces and the renderer's triangle collider answer
  different questions. Test both.
- Hold authored dimensions fixed when a seed varies relief. Reject an
  incompatible custom fit with the failing dimension or boundary.

Absolute resemblance to a particular cave is not a conformance criterion.
Inspect both layouts in matte from the approach and a second position.
System checks cover edit propagation, clearance and connectivity. Visual
review covers whether the enclosure, opening and next landing are legible.

## Placement and edits

The [land planner](../lib/land/caverns/plan.py) derives walk surfaces,
rock meshes and sockets from the selected layout. The
[authoring command](../tools/caverns/author.py) reads the recipe, invokes
the compiler and publishes the checked build with its pack. Run the command
from a checkout as shown in the example or use the installed entry point.

```sh
via-cavern world.toml chamber.toml --out build/chamber
via check build/chamber
```

Add `"land"` once to the host's `include` list. The host needs a surface
field, an approach at the cave floor elevation, an extent large enough for the
planned rock and terrain that can enclose the intended space. The plan does
not perform a geological survey or automatically build that ridge.
The native build resolves placement before the recipe creates its geometry.

| Recipe field | Meaning |
| --- | --- |
| `on` | Named host placement, for example `"approach"` or `"track.end"`. |
| `heading` | Optional clockwise bearing in degrees. A path supplies its tangent. |
| `width` | Clear mouth width, 2.5–8 m. Default 4 m. |
| `ledge_height` | Rise above the lower floor, 1.5–4 m. Default 3 m. Raising it also raises the ramp landing. |
| `skylight_offset` | Shift the chamber aperture along the local right axis, −3.5 to +3.5 m. The cleft is open above. |
| `ramp` | Enable the ramp, its walk surface and its connections. Default true. |
| `seed` | Integer variation of the rock surface. Named placements and route endpoints retain their dimensions. |
| `landmark` | Seat an asset from the host pack at the raised landmark station. |
| `section` | Optional host pack asset to replace the entrance section. |
| `profile_edits` | Optional local adjustments to the roof and side walls, in metres. |

## Local cross-sections

A profile edit shapes part of a run after the entrance fitting. Specify the
centre and radius in metres along the cave, starting at the mouth. Insets
are measured from the left or right wall looking into the cave. This
example lowers the roof and brings the right wall closer over the same
interval:

```toml
profile_edits = [{ at = 12, radius = 5, ceiling_drop = 4, right_inset = 2 }]
```

The same table accepts `left_inset`. Supply at least one positive displacement.
The values at the centre are the requested displacements in metres. They
taper to zero at both ends. Coordinates travel with the cave's host placement.
Omitting this field keeps the original geometry. The chamber supports roof
and wall edits. The open cleft supports wall edits. Its open sky has no
ceiling to lower.

The planner derives the visible enclosure, colliding rock, walk boundary and
terrain cuts from the edited section. A fitted entrance and the far cap
retain their joins. Overlapping edits or edits that compromise a protected
route are rejected before replacing a successful build. The fixed end is at
40 m. The chamber entrance fitting occupies the first 5 m and the cleft
fitting occupies the first 6 m. With the cleft ramp enabled, its crossing
and landings reserve the interval from 14 to 20 m.

The [matched walking views](../examples/caverns/README.md#edit-the-view-along-a-walk)
show an example of selecting the interval for a particular sightline.

## Fitted assets

An entrance asset carries mesh collision, an origin pivot, zero sink and six
measured glTF mount nodes. Use the ordinary `mount_` prefix for
`left_jamb`, `right_jamb`, `crown`, `seam_left`, `seam_right` and
`seam_crown`. Three describe the outside edge, and three describe the
join to the generated shell. Their placements must agree with the plan
within 0.015 m. Socket checks constrain the join; the artist owns the rock
between those measurements. A change of width can invalidate a fitted asset.

The output directory is an ordinary native build. Keep its adjacent
`<name>.inputs/` for the generated pack and `<name>.caverns.json` for the
placement and walk data. The example's variants use the same Godot loader
as other Via worlds. The stock compiler can check the delivered build;
authoring the recipe requires the preparer.


Both layouts are authored profiles with procedural geometry. The spatial
design is encoded in those profiles. This library covers two families of
interiors; it does not simulate cave formation. It requires an extra host
build to resolve placements before delivery. The recipe currently refuses
overlapping horizontal bounds for separate caverns, even if they are on
different levels. Multiple levels inside one layout are supported.
