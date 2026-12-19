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
