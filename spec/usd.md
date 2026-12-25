# OpenUSD

A finished world leaves Via as [OpenUSD](https://openusd.org) (R89). This chapter fixes the form,
`via-usd-1`: what a stage holds, the path each thing has and keeps, and what is left out and why.
The compiler knows nothing of it. `engines/usd/export.py` writes it from a build directory
([build.md](build.md)) and the pack files that directory names:

```
python3 engines/usd/export.py BUILD --out FILE [--pack DIR]
```

## 1. Rules

1. **The text stays the source** (principle 1). A stage is thrown away and made again, as a build
   is. Nothing reads one back into a world. An edit made in a 3D program goes in a layer of its own
   on top (section 7), which the next export does not touch.
2. **Everything has a place.** Each key and file of a build has a row in section 5 or, with its
   reason, in section 6. The conformance runner fails when the compiler writes one that has neither
   (`conformance.md` 5, U8). What one stage lacks is also named in it, in `via:not_carried` (section 6):
   on a model what that model lost, and on the world each kind of loss once.
3. **The same thing keeps the same path** from one build to the next (section 3).
4. **Same build, same bytes**, on every system and Python version (R26).
5. **Standard USD.** Only schemas that come with OpenUSD are used. What Via knows beyond them is a
   plain attribute or relationship whose name starts with `via:`.

## 2. Files

`FILE` ends in `.usdc` or `.usd` (binary), `.usda` (text) or `.usdz` (one package). Many programs
carry an older USD library: versions 23.5, 23.11, 24.3, 24.11, 25.5.1 and 26.11 of the official one
read the same stage from all three.

```
ford.usdc                      every name, place and fact
ford.usdc.parts/
  ground/0_0.usdc              ground, water and fields, up to 8 by 8 chunks to a file
  assets/oak.usdc              one model: materials, meshes, detail copies
  meshes/pier/deck.usdc        one generated mesh
  textures/bark_1f0c9a7be2d4.png
  exports/map/map.json         what an export step wrote, as written
  reports/diagnostics.json     the build's reports, as written
  written.json                 a digest of each file above
```

- The first file is small and holds every path of section 3. Each part is a payload: a program can
  open the world without it and load it on demand.
- **The two move together.** The folder has the file's whole name, so `ford.usda`, the same world in
  text, can stand beside `ford.usdc`. The next export to the same place replaces both.
- **A person's work is not replaced.** `written.json` names what the last export wrote, the first file
  with an empty name. The next one compares before it starts, and again before it replaces anything.
  It stops and names each file that is not on that list or no longer matches it, ten of them at most:
  a model put among the parts, or an edit saved into `ford.usdc`, which is what Save does in a program
  that opened it. Move such a file away, or delete it. What systems and programs leave in any folder
  does not count: `.DS_Store`, `._*`, `Thumbs.db`, `desktop.ini`, and the previews [Omniverse's
  tools](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/robot_setup/thumbnail_generator.html) keep
  in `.thumbs`.
- **Ground files go by place.** `ground/<x>_<y>` covers a square of 8 by 8 chunks, counted from the
  origin with `n` for minus, so a square keeps its file when the world grows. A file for each chunk
  would leave a large world with thousands to copy, sync and scan.
- An asset's and a mesh's file has the name's path (section 3). A step of it that Windows keeps for a
  device, such as `con`, gets a `-` in the file's name only, as in a build (`build.md` 3.4).
- **A `.usdz` is one file**: the same prims at the same paths with nothing to load later. A package
  may hold only layers, pictures and sounds, so the files under `exports` and `reports` are left
  out and named in `via:not_carried`. It has no list. The archive's comment is a digest of what it
  holds, and a package that another program wrote or changed is not replaced either.
- **A path that USD's library does not follow is refused**, for `FILE` with its folders and for what
  an export step wrote. It takes no control character and no `:SDF_FORMAT_ARGS:`, and a backslash
  only on Windows.
- `--pack` and the exit statuses are `build.md` 15.3's. A refusal leaves the earlier export as it
  was. Success prints a JSON summary: `bytes`, `instances`, `assets`, `textures` and `not_carried`,
  which is what the world's `via:not_carried` says, as short for thousands of models as for ten.

## 3. Paths that stay

Other people put their own layers on a Via world. Their edits name paths, so a path has to mean the
same thing after the next build. A name in a build ([identity.md](identity.md)) becomes a path by
splitting it at `.` and `#`:

| Name | Path |
|---|---|
| `cottage` | `/ford/instances/cottage` |
| `trees#s7000_12_n3` | `/ford/instances/trees/s7000_12_n3` |
| `town.houses#lot_3` | `/county/instances/town/houses/lot_3` |

What one maker placed, or one import brought, is therefore a group: it can be hidden, moved or
loaded whole.

- **Only the name is in the path.** A thing that moves, ground that changes and a new neighbour
  leave it alone. A chunk is never in a thing's path: `ford`'s `downstream` carries `cottage` into
  another chunk.
- **No two names share a path**, and no thing is also a group, because an id is unique across the
  world, whatever its table (`documents.md` 3). The exporter refuses a build where one would.
- **A chunk is named by its ground**: how many squares it has each way, then their side and its
  south-west post in whole millimetres, spelled as a scatter's key is (`identity.md` 2). So
  `/ford/chunks/c128x128_500_n64000_128000` has 128 by 128 squares of half a metre and starts 64 m
  west and 128 m north of the origin. An index would count from the extent's corner, and a world that
  grows to the south-west would hand every chunk's path to other ground. Growth by whole chunks keeps
  the paths. A narrower chunk at the edge gets a new one when it grows, and so does every chunk when
  growth of another size, a new `chunk` or a new `resolution` cuts the ground differently. One path
  never stands for other posts. So an edit of a ground's points either fits or lands on nothing, and
  section 7's list names it then.
- Ids and place keys are legal prim names as they are. Any other text is one step, whatever is in it:
  a meeting's name, which is two names; the name of a material, a mount, an output or a member of a
  span; a key of `params` or `attrs`. A character USD refuses, `:` and a first digit included, becomes
  `_X`, its hexadecimal code and `_`, in capitals because no id has them: `lane_east.start+ford` is
  `lane_east_X2E_start_X2B_ford`, `max-speed` is `max_X2D_speed`, and the material `stone.wet` is
  `stone_X2E_wet`. An empty name is refused.
- `via:name` on a prim holds the name as Via writes it (`via:asset` on an asset). Where a character
  was respelled, so does `displayName`, which programs show; a mount and an output have that alone.
- The promise covers every path in section 5. Inside a model, names come from the model's file and
  last as long as it does.

A path that changes for any other reason is a new version of this chapter's form, `via:stage`.

## 4. How a stage is built

**One model, many places.** `/ford/assets/oak` is a class. A placed thing is a prim that inherits it
and is `instanceable`, so a program holds one copy of the model however often it stands. An edit of
the class reaches every copy, from any layer. (Copies made by a reference miss an edit made in a
layer that joins worlds, section 9.) USD's point instancer opens faster, but its copies are rows of
an array and have no names, so nobody could edit one of them and find it again.

**Vertex colours.** A mesh without a picture shows them as they are. With one, they would have to
multiply the picture, which USD's standard surface cannot do. So the faces of such a mesh are in
groups of nearly one colour, each with a material of its own: the picture times the group's colour. A
group is a `GeomSubset` of the mesh, named like its material, and the family `materialBind` has every
face once. Where one group is enough, there is no subset. `primvars:displayColor` keeps the exact colour
of each vertex.

Faces that share a vertex are in one part, which is never cut and counts with the mean colour of its
vertices. Two colours are near when the square roots of their linear red, green and blue differ by a
tenth at most, and the three differences by a twentieth: a little lighter or darker, but the same hue.
In the file's order, a part that is near no group opens one with its own colour. Then each part goes to
the nearest, by the larger of the two measures as a share of its limit.

**Tint.** USD's standard surface cannot multiply a picture or a vertex colour by a number that
belongs to one thing. So a tint in use is a class `/ford/tints/oak/t48` that inherits the asset and
restates its colours, times 48/64. A plain colour and a vertex's colour are 1 at most. What multiplies
a picture may be more, so a tint above 1 makes a picture lighter too. A thing is drawn at the nearest
1/64, so off by at most 1/128 of the model's own colour; `via:tint` holds the tint exactly. A layer
that changes the asset's colours changes them here too, or its tinted copies keep the old ones.

**Detail copies.** With more than one, `model` has the variant set `LOD` with `LOD0`, the finest and
the default, `LOD1` and so on, the names [Unreal's importer looks
for](https://docs.unrealengine.com/4.27/en-US/API/Plugins/USDStageImporter/UUsdStageImportOptions/bInterpretLODs/index.html).
The nodes of copy 0 are under `model/lod0`, with or without the others. The set is on `model` and
not on the asset, because Apple's checker tries every choice on every prim that has one, and every
placed thing would have it.

**Ground.** Each chunk has one mesh, `ground`, over its posts, split south-west to north-east as
every reader draws it. A build without a `surface` field that holds other fields has the mesh level
at height 0 with the purpose `guide`, so that the fields still have their posts. Programs hide a
guide until asked. Ground materials mix by weight, and USD's standard surface cannot mix pictures.
So the ground shows the mix of their colours at each post (`build.md` 15.3), and the weights and
pictures are there for a program that can do better.

**Water.** The first field in name order tagged `water_level` is drawn as `water` in each chunk
where it stands above the ground, with the edge `build.md` 15.1 gives the Godot loader. It is
see-through where it is shallow.

**Collision** is UsdPhysics. An asset with any has one child, `collision`, a guide: a cube for
`box`; for `hull` and `mesh` the triangles of the finest copy, with the approximation `convexHull`
or `none`. A body is static. The ground and a mesh that `collides` are their own colliders.

**Kinds.** The world is an `assembly`, the tables of placed things and the groups in them are each a
`group`, and an asset, a chunk and a generated mesh are each a `component`, so a program that picks
or lists whole models picks these.

**Facts.** A `via:` attribute has the key's own name. A key that is `null` or not written has none.
Text is `string`, a count `int`, a measure `double`, a list of one of those its array, and a list of
points in plan `double2[]`. What Via passes through unread (`attrs`, `params`) takes the type of the
value it holds, `int64` for a whole number that needs it. A table is a namespace, so a bookmark's
`toward` is `via:attrs:toward:at` and `via:attrs:toward:name`, and a layer on top can change one
value and leave the rest to the next build. What no such type holds exactly is its JSON text. So is
a table with an empty key, since USD has no empty name, and a text with a zero byte, since USD ends a
text there. A zero byte in a name inside a model is refused.

## 5. Where everything goes

Paths below are under the world's prim. A key that ends in a name in angle brackets is kept by name.

| Key of `manifest.json` | In the stage |
|---|---|
| `world` | The world's prim, `/<world>`, which is the default prim. |
| `format`, `id`, `seed` | `via:format`, `via:id` and `via:seed` on it. `via:stage` holds `via-usd-1`. |
| `engine.epoch`, `engine.name` | `via:engine:epoch`, `via:engine:name`. |
| `frame.axes`, `frame.unit` | `via:frame:axes`, `via:frame:unit`. To USD: `upAxis` Z and `metersPerUnit` 1, Via's own, so no position is changed. |
| `frame.bearing`, `frame.extent`, `frame.posts`, `frame.resolution`, `frame.datum`, `frame.chunk`, `frame.chunks` | `via:frame:bearing` and so on. |
| `chunks[].at` | `via:at`, on the chunk's prim. That is named by its ground (section 3) and stands at its south-west post. |
| `chunks[].posts`, `chunks[].bounds`, `chunks[].count`, `chunks[].groups`, `chunks[].triangles`, `chunks[].digest` | `via:posts` and so on, on the chunk. Two exports are compared chunk by chunk with `via:digest`. |
| `chunks[].neighbours` | The relationship `via:neighbours`, to the chunks. |
| `chunks[].instances.<asset>` | The relationship `via:instances`, to each thing that stands in the chunk. |
| `chunks[].meshes`, `chunks[].features`, `chunks[].footprints` | The relationships `via:meshes`, `via:features` and `via:footprints`. |
| `chunks[].weights.<field>.file`, `chunks[].weights.<field>.materials` | One primvar on the chunk's `ground` for each material the chunk holds: `primvars:via:<field>:<material>`, a byte of the file over 255. The name `indices`, which USD keeps for itself, is `_X69_ndices` there. |
| `fields.<field>.file` | The field with the role `surface` is the height of the points of each `ground`. Any other is a primvar on it, `primvars:via:<field>`, a value for each post, with `.` and `#` in the name as `:` and `indices` as above. |
| `fields.<field>.cut` | The quads marked 1 are left out of `ground`, so they are neither drawn nor collided. |
| `fields.<field>.role`, `fields.<field>.type`, `fields.<field>.unit`, `fields.<field>.taxon`, `fields.<field>.tags`, `fields.<field>.min`, `fields.<field>.max` | `via:role` and so on, on `fields/<field>`. |
| `fields.<field>.posts`, `fields.<field>.cover` | A bounded field is for sampling and no reader draws it (`build.md` 6.3): `via:posts`, `via:cover` and its values, `via:values`, on `fields/<field>`. |
| `materials.<material>.colour`, `materials.<material>.file`, `materials.<material>.repeat` | A material, `materials/<material>`: the picture, a tile every `repeat` metres across the plan, or else the colour. Also `via:colour`, `via:file` and `via:repeat`. |
| `materials.<material>.digest`, `materials.<material>.params` | `via:digest`, `via:params:<key>`. |
| `assets.<asset>.files[].path`, `assets.<asset>.files[].digest` | The geometry of the class `assets/<asset>` (section 4), the first file as `LOD0`. Also `via:files` and `via:digests`. |
| `assets.<asset>.to_asset` | The matrix of `assets/<asset>/model`. Under it are the file's own nodes, in the file's axes. A stand-in's box lies in the asset's axes already, and the matrix is `via:to_asset`. |
| `assets.<asset>.bounds` | `via:bounds`, and `extentsHint`, so a program knows the size before it loads the model. |
| `assets.<asset>.collision` | `via:collision`, and the prim `assets/<asset>/collision` (section 4). |
| `assets.<asset>.mounts.<mount>.at`, `assets.<asset>.mounts.<mount>.rise`, `assets.<asset>.mounts.<mount>.face`, `assets.<asset>.mounts.<mount>.connector` | An empty prim, `assets/<asset>/mounts/<mount>`, placed and turned as the mount is, with `via:connector`. |
| `assets.<asset>.primitive`, `assets.<asset>.size`, `assets.<asset>.stand_in`, `assets.<asset>.colour` | The shape `build.md` 15.3 draws, a mesh `assets/<asset>/model/lod0/<shape>`. Also `via:primitive` and so on. |
| `assets.<asset>.source`, `assets.<asset>.footprint`, `assets.<asset>.origin`, `assets.<asset>.triangles`, `assets.<asset>.solidity`, `assets.<asset>.taxon`, `assets.<asset>.tags`, `assets.<asset>.pack`, `assets.<asset>.params` | `via:source` and so on; `via:params:<key>`. The asset's id is `via:asset`, which every copy inherits. |
| `instances.names` | The prim `instances/<name>`. |
| `instances.x`, `instances.y`, `instances.z` | `xformOp:translate`, in metres. |
| `instances.face` | `xformOp:rotateXYZ`: minus the bearing about Z, since a bearing runs clockwise. |
| `instances.scale` | `xformOp:scale`. |
| `instances.tint` | The class the thing inherits (section 4), and `via:tint` where it is not 1, which is what the asset says. |
| `instances.count` | `via:count` on `instances`. |
| `features`, `meets` | Their files have tables of their own, below. |
| `outputs.<output>` | `outputs/<output>/<feature>` for each feature named: a prim placed at the feature, whose relationship `via:feature` leads to it. A `bookmark` is a camera, set as `build.md` 15.1 sets Godot's. |
| `meshes[].name`, `meshes[].file` | A mesh, `meshes/<name>`, turned to Via's axes. |
| `meshes[].feature` | Its relationship `via:feature`. |
| `meshes[].material` | It is drawn with `materials/<material>`, or plain where that is `null`. |
| `meshes[].surface`, `meshes[].collides`, `meshes[].triangles` | `via:surface` and so on; a collider when it `collides`. |
| `exports.<step>.folder` | The step's files are copied to `exports/` in the parts folder. `via:files` on the prim `exports/<step>` names each. |
| `exports.<step>.output` | `via:output`. The members of a [`linear_spans`](linear-spans.md) output are also drawn, each at `exports/<step>/<member>`: stock as a placed thing under its whole matrix, a cord as a curve 0.02 m wide (ours). |

| Key of `features.json` | In the stage |
|---|---|
| `features[].name` | The prim `features/<name>`, a guide. |
| `features[].shape`, `features[].at`, `features[].points`, `features[].pieces[].outer`, `features[].pieces[].holes` | `via:shape`; a point is an empty prim, a path a curve and a region one closed curve for each ring, lines 0.1 m wide (ours). `via:pieces` holds how many rings each piece has, its outer ring first. A height the build does not give is the ground's as drawn. |
| `features[].kind`, `features[].authority`, `features[].layer`, `features[].attrs` | `via:kind` and so on; `via:attrs:<key>`. |
| `footprints[].instance` | The prim `footprints/<instance>`, a guide, whose relationship `via:instance` leads to the thing. |
| `footprints[].pieces[].outer`, `footprints[].pieces[].holes`, `footprints[].kind`, `footprints[].authority`, `footprints[].layer`, `footprints[].attrs` | As a feature's. |

| Key of `meets.json` | In the stage |
|---|---|
| `meets[].a`, `meets[].b` | The prim `meets/<a+b>`, with `via:a` and `via:b`. The relationship `via:between` leads to the thing, the placed set or the feature that owns each mount. |
| `meets[].x`, `meets[].y`, `meets[].z_a` | Where the prim stands. |
| `meets[].z_b`, `meets[].gap`, `meets[].face_a`, `meets[].face_b`, `meets[].turn`, `meets[].connector_a`, `meets[].connector_b` | `via:z_b` and so on. `z_a` is there as well. |

| File of the build | In the stage |
|---|---|
| `manifest.json`, `features.json`, `meets.json` | The tables above. |
| `fields/<field>`, `weights/<field>/<chunk>`, `instances/<column>`, `meshes/<mesh>` | The keys above that name them. |
| `export/<step>/<file>` | `exports/` in the parts folder, by `exports.<step>.folder` above. |
| `diagnostics.json`, `changes.json` | `reports/` in the parts folder, named by `via:diagnostics` and `via:changes` on the prim `reports`. |

## 6. What is left out

| Left out | Why |
|---|---|
| `files` | It names and fingerprints the files of the build directory, which a stage does not have. `via:id` stands for all of them. |
| `run` | How the build was asked for: the program's version, its flags and its inputs. It is not part of the world and not in `via:id`. |
| `locations` | Where the pack lay on the machine that built the world. The stage holds what was read from it. |
| `.previous` | The build before this one. A reader needs one of them. |

A model's file can hold what a build has no word for. Its copyright notice is kept, as
`via:copyright` on the asset. These are not: skins, animations, cameras, shape keys, points and lines,
parts without positions, vertex data beyond positions, normals, colours and texture coordinates,
`extras`, extensions, scenes other than the one it opens with, and pictures that are not PNG or JPEG.
Nor is what USD's standard surface cannot say: a texture's nearest filter, and the shades of vertex
colour over a texture that are finer than its groups of faces (section 4).

`via:not_carried` names what a stage lacks. On an asset it lists what that model lost, and on a ground
material a picture that is not PNG or JPEG. Where nothing is lost there is none. The world's names each
kind of loss once, with how many models or materials have it and the first of them by name, such as
`skins (models: 12, first fox)`. It also has each key this exporter does not know, and the folder of each
file it does not know.

## 7. Layers on top

A layer that says `subLayers = [@./ford.usdc@]` holds only its own edits and stays a separate file.
Write one by hand, with the official library or in a program that edits stages. Blender does not:
it reads a stage into a scene of its own and saves whole files. This one moves the cottage and
paints it:

```
#usda 1.0
(
    defaultPrim = "ford"
    metersPerUnit = 1
    subLayers = [@./ford.usdc@]
    upAxis = "Z"
)

over "ford"
{
    def Material "red"
    {
        token outputs:surface.connect = </ford/red/surface.outputs:surface>

        def Shader "surface"
        {
            uniform token info:id = "UsdPreviewSurface"
            color3f inputs:diffuseColor = (0.7, 0.05, 0.05)
            token outputs:surface
        }
    }

    over "instances"
    {
        over "cottage" (
            instanceable = false
            prepend apiSchemas = ["MaterialBindingAPI"]
        )
        {
            rel material:binding = </ford/red> (
                bindMaterialAs = "strongerThanDescendants"
            )
            double3 xformOp:translate:mine = (0, 6, 0)
            uniform token[] xformOpOrder = ["xformOp:translate:mine",
                "xformOp:translate", "xformOp:rotateXYZ", "xformOp:scale"]
        }
    }
}
```

| To | Say |
|---|---|
| Move a thing from wherever Via puts it | A translate of your own, first in `xformOpOrder`, as above. |
| Put a thing at one place for good | A value for `xformOp:translate`. |
| Change the look of one thing | `instanceable = false`, then a material, as above. |
| Hide a thing or a group | `active = false` on it. |
| Change every copy of a model | An edit on `/ford/assets/<asset>`. |
| Put your own model in place of one | `active = false` on the asset's `model`, and your file beside it, as below. |
| Draw a coarser copy | `variants = { string LOD = "LOD1" }` on the asset's `model`, or on one thing's once it is not `instanceable`. |

This one puts a finished house, made in Blender or elsewhere, where Via drew a box. Every copy
shows it, and the mounts and the collision stay:

```
over "ford"
{
    over "assets"
    {
        over "house_low"
        {
            over "model" (
                active = false
            )
            {
            }

            def "mine" (
                prepend payload = @./my_house.usdc@
            )
            {
            }
        }
    }
}
```

Such a file has to be in the asset's axes (`assets.md` 2.3): metres, Z up, the front toward +Y, the
placing point at the origin. USD neither turns nor scales what it joins. Via placed each copy by the
size of its own model, so a larger one may stand in its neighbour. A tint (section 4) does not reach
it.

An edit of a whole array, such as a mesh's points or colours, needs a mesh that still has as many. The
ground does under the same path (section 3). Water, a generated mesh and a model may not, once their
source has changed.

An edit of a thing that a later build no longer has lands on nothing, and USD does not say so. To
list such edits, compare the edit layer's own paths with the stage:

```python
from pxr import Sdf, Usd
stage, lost = Usd.Stage.Open("edits.usda"), []
stage.GetRootLayer().Traverse(Sdf.Path.absoluteRootPath, lambda path: lost.append(path)
    if path.IsPrimPath() and not stage.GetPrimAtPath(path).IsDefined() else None)
print(*lost, sep="\n")
```

## 8. Loading a part of a world

Opened with nothing loaded, a stage has every name, place, fact and size. `stage.Traverse()` passes over
what is not loaded, so it finds no chunk with ground and no thing whose model is a file;
`stage.Traverse(Usd.PrimIsActive & Usd.PrimIsDefined & ~Usd.PrimIsAbstract)` finds them all. So does
`GetAllChildren()` where `GetChildren()` does not. A chunk and a thing are each loaded on their own:

```python
stage = Usd.Stage.Open("ford.usdc", Usd.Stage.LoadNone)
chunk = stage.GetPrimAtPath("/ford/chunks/c128x128_500_64000_128000")
wanted = [chunk.GetPath()]
for name in ("via:instances", "via:meshes"):
    wanted += chunk.GetRelationship(name).GetTargets()
stage.LoadAndUnload(wanted, [])
```

Blender and other programs load all of a file, and a very large world is too much for them. Give them a
part of it. This one is a chunk, the things and meshes in it, and their materials:

```python
part = Usd.Stage.OpenMasked("ford.usdc", Usd.StagePopulationMask(
    ["/ford/chunks/c128x128_500_64000_128000"]))
part.ExpandPopulationMask(lambda rel: rel.GetName() in (
    "via:instances", "via:meshes", "material:binding"))
part.Flatten().Export("part.usdc")
```

The part is a copy. An edit saved into it reaches neither the world nor the next part, so edits belong in
a layer over the world (section 7). Name that layer here in place of `ford.usdc`, and the part shows
them. Its pictures are named by their full path on this computer, so on another it opens without them.

## 9. Joining and choosing

**An import** (`composition.md`) is already part of the build that brings it: its things were
settled on the finished ground and their names start with its id, so it is a group in each table.
It is not a reference to the imported world's own stage, which would show other heights and other
things: of `quay`'s 367 things 174 keep their names in `county`, and each of those stands at another
height, by 0.4 m at the least.

**Worlds built apart** are joined by a layer with a payload for each, in the frame they share or
with a transform of their own. Edits already made over one world come along when the payload names
the edited layer:

```
def Xform "island" (
    kind = "assembly"
)
{
    def Xform "north" (
        prepend payload = @./north.usdc@
    )
    {
    }

    def Xform "harbour" (
        prepend payload = @./harbour_edits.usda@
    )
    {
        double3 xformOp:translate = (0, -2000, 0)
        uniform token[] xformOpOrder = ["xformOp:translate"]
    }
}
```

Such a world loads in two steps. `stage.Load("/island/north", Usd.LoadWithoutDescendants)` brings its
names, places and facts, and `stage.Load("/island/north")` the ground and the models as well.

**Named changes** (`documents.md` 6) are variants: one export for each, and a layer that chooses.
Edits written outside the variants hold for all of them, because names do:

```
def Xform "ford" (
    prepend variantSets = "change"
    variants = {
        string change = "none"
    }
)
{
    variantSet "change" = {
        "downstream" (
            prepend payload = @./ford_downstream.usdc@
        ) {
        }
        "none" (
            prepend payload = @./ford.usdc@
        ) {
        }
    }
}
```

A variant's name may not hold the `+` that joins two changes on the command line: write `_`.

## Conformance

The cases of [conformance.md](conformance.md) run the compiler, so what they hold of this chapter is
U8: no build has a key or a file without a row here. The export itself is tested by
`engines/usd/test_export.py`. A case marked USD also needs the official library, `usd-core`. The
rest need Python alone and run on every system.

| Case | What holds |
|---|---|
| `test_every_key_has_a_row` | The exporter knows the keys that have a row above, no more and no fewer. The made-up build the other cases use holds every one. |
| `test_same_build_same_bytes` | That build gives the pinned bytes in all three forms, twice. |
| `test_a_name_is_a_path` | Section 3's table and its respelled names, a name that is one step and shows as written, and a file name Windows would refuse. No two texts share a spelling, and each spelling reads back as its text. |
| `test_two_names_on_one_path_are_refused` | Two names on one path, a thing that is also a group, and a chunk or a ground's material listed twice. |
| `test_a_chunk_is_named_by_its_ground` | The world grows to the south-west: each chunk keeps its path and its file while `via:at` changes. A narrower chunk at the edge, the same one grown, and finer squares each have another path. |
| `test_a_thing_is_a_copy_at_its_place` | What each thing inherits, and its place, turn, scale and name. |
| `test_a_tint_restates_the_colours` | Tinted pictures, vertex colours and plain colours, in every detail copy. A tint above 1 takes a dark colour up, a light one to 1 and what multiplies a picture past it. |
| `test_facts_keep_their_type` | Section 4's types, a value of each kind, and a model's copyright notice. |
| `test_the_ground_holds_every_field` | Heights, a cut, mixed colours, fields, weights and a bounded field. |
| `test_a_feature_is_a_guide` | A region's rings and a path, on the ground as drawn, a point and a footprint. |
| `test_water_ends_under_its_shore` | Which quads are drawn, the edge and the opacity. |
| `test_what_things_bump_into` | A box off the middle, a hull and the triangles themselves, of a model with a mirrored part and of a drawn shape, a mesh, the ground and nothing. |
| `test_a_model_carries_what_usd_can_say` | A model's materials and pictures, its nodes, its detail copies, its mounts and a stand-in. |
| `test_faces_are_grouped_by_colour` | Three parts under one picture, two of nearly one colour: two groups that have each face once, and their materials, in every detail copy and under a tint. A part whose colours shade is not cut. |
| `test_a_part_is_in_the_nearest_group` | How near is near, for dark and light colours and for another hue. Which group is nearest, which faces are one part, and its mean colour. |
| `test_flat_colours_are_exact` | Parts of flat colours far apart, and a mesh of one colour, under a picture: nothing is lost. |
| `test_a_picture_is_png_or_jpeg` | Both kinds, a long name cut short, and a ground picture of another kind: it is named, and the material shows its colour. |
| `test_what_models_share_is_read_once` | Three models that name one picture. One in another folder has its own picture by the same name. The summary is as long as with one model. |
| `test_a_material_is_tiled_across_the_plan` | A ground picture and a generated mesh under it. |
| `test_a_bookmark_is_a_camera` | Where it stands and looks, and that another output is no camera. |
| `test_what_is_left_out_is_named` | A key, a table and a file without a row, what a model loses, on its asset and once on the world, and what a package leaves out. |
| `test_the_command_line` | A file in the folder one is in, `--pack` for a pack that has moved, the summary, and a build of another format. |
| `test_files_of_steps_and_reports_come_along` | They are copied unchanged. |
| `test_a_package_is_one_file` | What it holds, and where each file starts. |
| `test_what_usd_cannot_hold_is_refused` | A zero byte in a model's names, an empty name, a whole number or a colour its type has no room for, and a path the library does not follow. One with `@@@` in it is written so that it does. |
| `test_a_refusal_leaves_the_earlier_export` | A missing model, a part whose colours, normals, texture coordinates or triangles do not fit its vertices, a number no float holds, a missing folder, and a file another program holds open. |
| `test_a_persons_work_is_not_replaced` | An edit saved into the stage or a part, a file put among the parts, and a stage or package of another program. Each is named before anything is written, nothing changes, and once it is away the export goes on. So is a file that comes while the export runs. |
| `test_an_export_replaces_the_one_before` | Nothing of a larger world stays behind, nor what systems and programs leave in a folder. |
| `test_a_world_with_little_in_it` | USD. No field, fields without ground, ground alone, and materials bound to nothing. |
| `test_a_made_up_build` | USD. All three forms are the same stage, every checker accepts them, every value is where this chapter puts it, and places and triangles are the glTF export's. |
| `test_edits_outlive_a_rebuild` | USD. Section 7's layer as printed, and an edit of a chunk's ground, over a build and over a later one: the cottage moved, a tree gone, the land grown. Section 7's list names the edit of the tree. |
| `test_an_edit_of_the_ground_fits_or_is_named` | USD. A person raises the points of the narrower chunk at a world's edge. When that edge has grown, section 7's list names the edit and no ground has it. |
| `test_each_kind_of_edit` | USD. The other rows of section 7's table, and a material over a mesh with groups of its own. |
| `test_a_model_of_ones_own` | USD. Section 7's second layer as printed, over a box, a model and a stand-in, in all three forms. |
| `test_a_part_of_a_world` | USD. Section 8 as printed: what each loop and each list of children finds, a chunk loaded, and a part that shows what the world shows there, with a person's edits. |
| `test_worlds_joined_and_chosen` | USD. Section 9 as printed, a joined world's names without its models, and an edit of one world's model from the joining layer. |
| `test_ford_rebuilt_under_edits` | USD, and the `via` program. Section 7's layer over `ford`, over its `downstream` and over `ford` grown by a chunk to the west and the south. |

## Open

- **Copies without names.** Every thing has a prim of its own, however many there are. Blender feels it
  most: it opened 300,000 things in 23 to 36 s and needs about 3 GB for each 100,000. The official
  library took 3 to 10 s and 1.4 GB. (A made-up world of 37 models at 25,000 to 300,000 things, several
  runs each on an Apple M4 Pro. With little else to do it took 23 to 24 s and 3 to 5 s; the higher
  figures are from hours when it was busy. The cost rises evenly, so there is no number at which it
  breaks.) Should a reader need copies without names, that is an option for the person exporting. A
  count never switches it on, or a world that only grew would lose its paths.
- **UsdLod**, the detail schema [new in OpenUSD
  26.08](https://aousd.org/blog/announcing-openusd-v26-08-key-features-and-improvements/). A reader
  without it would draw every copy at once. Taken up when Blender and Apple's tools ship it.
- **The other direction**: a USD model as a pack asset (`assets.md` 2). A proposal, not part of this
  chapter.
- **Readers not yet tried**: Houdini, Omniverse, Unreal and Unity.
