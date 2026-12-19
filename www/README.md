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
VIA_REPO=/path/to/via VIA_REF=v1.0.0a2 pnpm build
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
| `public/_headers` | Long caching for content-hashed files on Cloudflare Pages or Netlify |

## What the site may say

Only what [the charter](../docs/charter.md) says via is today. Engines via does not support yet
are shown dimmed and marked "soon". Every picture is a real build.

## The Play pages (local branch only)

`/play/` runs via's real compiler in the browser, unchanged. The world is Highwater, the valley in
the home page film. A brush stroke adds text to `world.toml`; the compiler rebuilds the valley from
that text. `/play/tree/` runs via's tree generator (`lib/vegetation`, Python), also unchanged.
Both are a first cut with shortcuts that [the editor plan](../docs/plan-editor.md) replaces.

```sh
sh compiler/build.sh          # needs: rustup target add wasm32-wasip1, and PYTHON=3.10 or later
node compiler/check.mjs       # runs the same build in Node with each kind of edit
```

| | |
|---|---|
| `compiler/` | `via-play`, a small crate on the engine as it is, built for `wasm32-wasip1`. It passes text in and the built world out. |
| `compiler/build.sh` | Builds `public/play/via.wasm`, then runs `bundle.mjs`. Reads the repository, never writes to it. |
| `compiler/bundle.mjs` | Writes what the pages read: the valley with its model pack (made by `examples/highwater`'s own script), the tree generator's sources and textures, and the Python runtime (Pyodide) that runs it. |
| `compiler/valley` | Highwater's text with the page's few additions, and `lib/brush`, the small library the brushes write. |
| `compiler/tree/grow.mjs` | The worker that runs the tree generator. |
| `components/play` | The pages. `wasi.ts` gives the compiler its files from memory, `strokes.ts` writes the text, `view.ts` draws the valley, `tree-view.ts` draws a tree, `look.ts` is the light and air both share. |

The light, sky, mist and water colours follow the film (`examples/showreel/short/landscape.py`).
The film is the least the pages should look like, not the goal.

Two fields in the valley's text exist for the page to draw from: `way`, the distance to the nearest
road, and `cover`, where grass grows. Nothing is shown that is not really there: no staged growing,
no stand-in results.

Limits: no Python steps in the valley build, so no streets of houses laid by a library, and no
erosion. The page leaves out one message, about two paths crossing, when one of them is a brush
mark. The tree generator's `natural` look is not offered: it takes about ten seconds even outside
a browser. Drawing is WebGL 2. Not yet checked in Safari, Firefox or on a phone.
