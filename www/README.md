# viaengine.org

The website for via: the home page and the docs. Next.js + Fumadocs, exported as a static site.
The docs are this repository's own Markdown, copied in at build time; edit the repository, not
the site.

## Run it

```sh
pnpm install
pnpm dev           # sync the docs from this repository, then a dev server at http://localhost:3000
pnpm build         # sync, then write the static site to out/
pnpm start         # serve out/ at http://127.0.0.1:8765
```

The sync reads the committed state (`HEAD`), never the working tree. Build from another
checkout or a release tag:

```sh
VIA_REPO=/path/to/via VIA_REF=libvia-v1.0.0a3 pnpm build
```

## Layout

| Path | What |
|---|---|
| `app/(home)/page.tsx` | The home page |
| `components/landing/` | The home page's slider, compare view and copy buttons |
| `app/docs/` | The docs pages (Fumadocs) |
| `scripts/sync-docs.mjs` | Copies the repository's Markdown into `content/docs/`, its pictures into `public/repo/`, and the home page's film and pictures from `docs/reports/` into `public/assets/` (all generated, not committed) |
| `lib/source.ts`, `lib/shared.ts`, `lib/layout.shared.tsx` | Fumadocs setup: content, site name, GitHub, logo in the docs header |
| `source.config.ts` | Markdown options |
| `public/assets/` | Home page pictures made for the site: the slider, the compare view, engine logos |
| `public/brand/` | The via logo files |
| `design/logo/final.py` | Writes the logo's vector files from the same solid as the 3D render |
| `design/og/` | The picture a shared link shows (`public/og.png`). `contours.mjs` builds Highwater and draws its height field as contour lines and its trees as dots; `og.html` sets the text, in one typeface; `render.sh` draws the picture. Committed, so the host draws nothing |
| `public/_headers` | Long caching for content-hashed files on Cloudflare Pages or Netlify |

## What the site may say

Only what [the charter](../docs/charter.md) says via is today. Engines via does not support yet
are shown dimmed and marked "soon". Every picture is a real build.

## The Play pages

`/play/` runs via's real compiler in the browser, unchanged. The world is Highwater, the valley in
the home page film. A brush stroke adds text to `world.toml`; the compiler rebuilds the valley from
that text. `/play/tree/` runs via's tree generator (`lib/vegetation`, Python), also unchanged.
Both are a first cut with shortcuts that [the editor plan](../docs/plan-editor.md) replaces.

The valley is not a copy. On every `pnpm dev` and `pnpm build` the site reads the example as it
is: its text from `examples/highwater`, and its models from the example's own script, run under
Node in the Python runtime the tree page already ships. Change the example and the page changes
with it. The same step then builds each world with the committed compiler and stops the site
build, saying why, if one no longer builds.

So `pnpm build` is the whole deploy: the host needs Node only (22.18 or later), and the files are
served from the site itself. One file is committed because it needs Rust to make, the compiler
built for the browser, with a note of the engine source it came from (`compiler/built-from`).

How it stays current as the engine and the examples change:

- An example changes: the page follows on the next site build. Nothing to do.
- The engine's crates change: the page keeps running the committed compiler, and the site build
  says it is behind. Nothing breaks and no pull request is blocked. Refresh it when the page
  should show the newer engine, with the two commands below, and commit the result.
- A change would break the page: the `www` job in CI (`.github/workflows/www.yml`) builds the site
  as the host does, then builds the page's compiler from the change's own engine and runs the
  page's worlds and edits with it. It fails there, in the pull request.

```sh
sh compiler/build.sh          # needs: rustup target add wasm32-wasip1
node compiler/check.mjs       # runs the same build in Node with each kind of edit
```

| | |
|---|---|
| `scripts/play-files.mjs` | Writes what the pages read into `public/play/` (not committed). `WORLDS` at its top lists the worlds shown, one entry each: the example's folder, the keys the page sets (the valley is built at 4 m posts so it answers while you paint), and the page's additions. |
| `compiler/valley/page.toml` | What the page adds to Highwater, put after the example's text: three fields the page draws from, a lane and three buildings. Keep it small. |
| `compiler/valley/lib/brush` | The small library the brushes write. |
| `compiler/` | `via-play`, a small crate on the engine as it is, built for `wasm32-wasip1`. It passes text in and the built world out. |
| `compiler/build.sh` | Builds `public/play/via.wasm`. Reads the repository, never writes to it. The machine's own folder names are kept out of the file. |
| `compiler/tree/grow.mjs` | The worker that runs the tree generator. |
| `components/play` | The pages. `wasi.ts` gives the compiler its files from memory, `strokes.ts` writes the text, `view.ts` draws the valley, `tree-view.ts` draws a tree, `look.ts` is the light and air both share. |
| `components/play/touch.ts` | Touch screens: the valley opens in a top quarter view; two fingers slide the ground with them, pinch to zoom and twist to turn, both about the middle of the screen, and the camera stays over the land. One finger paints; a touch waits a tenth of a second before it paints, so a two-finger move leaves no stroke. |

To show another example, add an entry to `WORLDS`. Its folder needs a `build.py` with
`prepare(out)` that writes `world.toml` and the models, as Highwater's has. An example whose build
runs Python steps cannot be shown yet: the compiler in the page runs none.

The light, sky, mist and water colours follow the film (`examples/showreel/short/landscape.py`).
The film is the least the pages should look like, not the goal.

Two fields in the valley's text exist for the page to draw from: `way`, the distance to the nearest
road, and `cover`, where grass grows. Nothing is shown that is not really there: no staged growing,
no stand-in results.

Limits: no Python steps in the valley build, so no streets of houses laid by a library, and no
erosion. The page leaves out one message, about two paths crossing, when one of them is a brush
mark. The tree generator's `natural` look is not offered: it takes about ten seconds even outside
a browser. Not yet checked in Safari, Firefox or on a phone.

Drawing is three.js on WebGPU, with the shaders written as nodes (`three/tsl`). A browser without
WebGPU gets the same picture from WebGL 2, which three.js falls back to by itself; add `?webgl` to
a Play page's address to see that path. Nothing is installed and nothing runs on a server: the
compiler is WebAssembly, and so is the Python that runs the tree generator. A first visit to the
valley fetches about 7 MB and to the tree page about 15 MB, before the host's compression.

Time to draw one frame of the valley, 2080 by 1620 pixels on an M4 Pro, each frame waited for until
it was finished, the old viewer and the new one timed one after the other (2026-12-20):

| Quality | View | WebGL 2 viewer before | WebGPU viewer |
| --- | --- | --- | --- |
| high | the film's view | 51 to 71 ms | 21 ms |
| high | among the trees | 54 to 60 ms | 26 ms |
| high | from above | 32 to 43 ms | 11 to 12 ms |
| medium | the film's view | 14 to 22 ms | 12 ms |
| medium | among the trees | 16 to 25 ms | 15 to 16 ms |
| medium | from above | 11 ms | 4 ms |
| low | any | 3 to 5 ms | about 1 ms |

Most of that came from how a frame is put together, not from WebGPU by itself: the scene is drawn
once where it was drawn twice, and the steps after it no longer work on smoothed-edge pictures.
After that table was taken, models out of sight were cut to their outlines and small plants lose
their detail sooner, which took the triangles drawn at the film's view from 5.8 to 4.1 million;
that step has not been timed.
