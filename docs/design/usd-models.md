# USD models in packs

A proposal, written 2026-12-24 beside `spec/usd.md`. Nothing here is built. A world leaves Via as
OpenUSD; this page asks the other question, whether a pack may bind a model that is a USD file.

**Proposed: convert at the pack's door.** A tool outside the build turns a USD model into a GLB, and
refuses what a GLB cannot hold. The pack binds the GLB. The compiler goes on reading one format.
`spec/assets.md` already says that other formats are converted outside the build, and that a user's
case reopens it. This page says by what, so that the first real pack that comes as USD finds a plan.

## What works today

A USD file can already take a model's place in a finished world. The pack binds a GLB or a plain
box, which the compiler places by, and a layer on top of the export puts the other file there
(`spec/usd.md` 7, "Put your own model in place of one"). Every copy shows it, and the edit outlives
the next build. The two have to agree in size, since Via places by its own.

## What was tried

Through Blender 5.3 without a window: import the USD model, export a GLB, measure both with
`via pack list` (1.0.0a3).

| Model | Outcome |
|---|---|
| Seven models of our own, from Breakwater's bridge to a floor tile, as `engines/usd` writes them | The same box, footprint and triangle count as the GLB they came from, to the millimetre. |
| A hand-made one: centimetres, Y up, a part by reference, two sizes as variants, a proxy | The right size, with the chosen variant and without the proxy. |
| The same with a mesh smoothed by subdivision | It arrives as its cage: 12 triangles, and nothing says so. |
| The same with a point instancer | The export stops with an error. With modifiers left unapplied it writes a model 10 m wide that should be 4 m. |

So the plain case is easy, and the danger is the last two rows: a wrong model that looks like an
answer. No model made by another studio's tools was tried.

## Three ways

| Way | What it takes | What it costs |
|---|---|---|
| **Convert at the door** | One Python tool, run by whoever makes the pack. It reads with the official library, `usd-core`, and writes through the GLB code we have. | The author needs `usd-core`, which has no build for Windows on ARM. A pack holds the source and its GLB, and someone has to convert again after an edit. |
| **Our own reader in the compiler** | A Rust reader for the text, binary and package forms, and for what USD does before there is a mesh: references, payloads, variants, inherits, instances, units, axes. | Far more than the 1,249 lines that read glTF now. Each reader of a build would need the same, or the build would have to carry a converted copy, which changes `spec/build.md`. |
| **The official library in the compiler** | Linking C++ to `via`. | It ends the one Rust binary (R20), and every system we release for needs its own build of that library. |

The readers decide it. A reader draws the pack's own file, and [Godot's list of 3D
formats](https://docs.godotengine.org/en/4.6/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html)
has no USD. If the compiler accepted a USD model, the Godot loader would have nothing to draw until
somebody converted it. All three ways need the conversion, so it may as well come first, where its
faults can be seen.

## The tool, if it is built

1. It takes a USD file and writes a GLB in metres with Y up. Variants are chosen on the command line.
2. It refuses, with the prim's path: a subdivided mesh unless told to take the cage, a texture or
   material glTF has no word for, and anything skinned or animated.
3. It reads the GLB back and compares box and triangles with the stage. A difference is an error.
4. Same file, same bytes, so a GLB in version control changes only when the model does.
5. A second, separate step: the export could put a pack's own USD file back in place of the GLB it
   was measured by, if the pack says where it is in `params`, which the compiler hands on unread.
   That keeps a studio's materials whole on the way out. It needs no compiler change either.

## What would change this

- Packs that change daily, where converting again is forgotten. Then the tool records which file
  each GLB came from, and a check reports one whose source has changed since.
- A reader Via supports that draws USD itself and glTF badly. None does today.
