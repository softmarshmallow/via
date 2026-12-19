# Plan: the browser build and the editor move into via

Written 2026-12-18. On 2026-12-20, after the website merged on its own, the owner said to follow
this plan. **The seven decisions below still need writing as rulings before engine code changes.**

## How the work runs

- On the local branch `wasm`, in its own worktree, started from `origin/main` after the website
  merged. **Never pushed**: the branch's push target is a remote that does not exist, and a
  `pre-push` hook refuses it. How it lands is the owner's call when it is ready.
- The engine core is changed on this branch, so upstream is pulled in from time to time: fetch,
  then rebase onto `origin/main` (the branch is set to rebase on `git pull`). Settle conflicts in
  engine files on every pull rather than letting them pile up.
- The Play page and the browser build came in as they were (`www/compiler`, `www/components/play`,
  `www/app/(home)/play`). They build from this branch's own commit now, not a pinned one. The
  stages below replace their shortcuts one by one.

## Chunks (owner, 2026-12-20)

The work is cut into chunks, each focused and shippable. **Chunk 1 is the only one in progress.**
The rest of this page describes chunks 2 and 3 and is not ratified.

**Chunk 1: the web demo.** A small, fast, good-looking demo on the website. No charter ruling and
no engine change.

- A demo crate beside the site (`www/compiler`), outside the engine's workspace, on the engine
  exactly as it is. The engine is compiled for the browser's file sandbox (WASI); the page supplies
  the files from memory. No patch script.
- One world, the film's valley (Highwater), and six tools: raise, dig, road, house, water, look.
- A look pass. The home page film and the gallery are the **minimum** bar (owner, 2026-12-20): the
  demo has to look at least that good side by side, and is expected to look better. The owner judges.
  Textured ground from the build's own material weights, richer models compressed for the web,
  sky, soft shadows, haze, water, and dense ground cover driven by the build's data.
- Textures and materials the engine already ships are used before anything new is brought in.
- Vegetation has to look good. A second, dedicated tree demo shows it on its own: the engine's tree
  generator, unchanged, run in the page by a Python runtime.
- Nothing staged (owner, 2026-12-20): no effect that pretends something is happening, such as a
  tree scaling up as if it grew. What is generated has to look good as it is.
- Drawing is on WebGPU where the browser has it, WebGL 2 where it does not (owner, 2026-12-20).
  Done for both pages; the timings before and after are in `www/README.md`.
- Quality levels so laptops and phones stay smooth. Checked in Safari, Firefox and on a phone.
- On the site, loaded only when opened.

Accepted for this chunk: the demo calls the build directly instead of the `via` command's route,
finds roads in the text by pattern, and hides one warning. Chunk 2 removes those.

**Chunk 2: unify with the engine.** Edits owned by the engine (`via edit`), one session, the
browser as a tested target, the crossing rule, the speed fix. Needs the rulings below.

**Chunk 3: the editor.** Editor ownership and the charter, a general web reader, `via open`,
streets of houses (they need Python today).

## In short

The Play page showed two things worth keeping: via's compiler runs in a browser, and a brush can be
one more author of the text. This plan makes both part of via.

- **The engine owns the editing**, not only the building: turning "a road from here to here" into
  text is done in Rust, once, for the window, the command line and an agent alike.
- **The window is thin.** It draws, takes the pointer, and asks the engine. It holds nothing the
  text does not.
- **Text stays the only source.** That principle does not move. The charter's line "we do not own
  an editor window" does, and it needs your ruling first.

## What we know

All measured on 2026-12-18 at commit `af41223`, on this Mac, with the browser build running in Node
(Chrome's engine). Steps were not run on either side: this compares reading and building a world.

| Question | Answer |
|---|---|
| Does it give the same world? | 1,086 worlds (every test world and example) through both builds. 1,084 agree on ground, placed objects and messages. The other 2 differ only in the operating system's wording of "can't read this file". No crashes. |
| How fast? | 30 of the 43 examples build in under half a second. `townland` takes 6 s, `city` 9 s, `atlas` 78 s. Usually 2 to 4 times slower than native. |
| Why is the wooded glade slow? | About 83% of its time is one function, the nearest point on a path. It uses 128-bit arithmetic, which browsers do slowly. Fixable, and the fix should help native builds too. |
| How big? | 1.5 MB compressed for the compiler. |
| What did the compiler need? | One change: read files through a replaceable source. |

The comparison is kept in `www/compiler/parity/`.

## What can't be promoted as it is

The demo was built to find out. These are its shortcuts.

| In the demo | Why it can't stay | Where it belongs |
|---|---|---|
| File reads swapped by a search-and-replace script | Breaks when the code moves | Engine: a file source that the reader and the model take as an input |
| The page calls the build directly; the `via` command goes through the build graph | Two routes in. The rules say "one way in: no second core" | Engine: one session both use, held equal by a test |
| `strokes.ts` finds roads in the text by pattern matching | Breaks on text it did not write | Engine: edits as operations on the parsed document |
| `strokes.ts` has its own nearest-point-on-a-road sum | A second copy of geometry the engine already does exactly | Engine: ask for the place under a point |
| A private format for the result | Nobody else can read it | Engine: the build's own columns, in memory |
| Map size, sea level and colours written into the viewer | Works for one island | Read from the build and the pack |
| One warning hidden by the page | The window must not decide what is a fault | Engine: decision 5 |
| Hill, hollow and yard kinds | Fine as they are: ordinary data | A library, `lib/brush` |

## The pieces

```
 window (editor/)        agent        via edit
        \                  |             /
         edits as text:  add, change, remove, place       new, engine
                           |
         session:  open files, edit, build, ask           new, engine
                           |
         the compiler as it is today
                           |
         the build, read by engines/web                   new, a reader
```

**Session.** Open a world from a set of files, change its text, build, ask questions. In memory, with
no processes or disk. It adds no document reader, maths, raster or store of its own.

**Edits as text.** A small set of operations: add a named thing, change a key, remove a thing, find
the place under a point ("on `road`, 0.4 along, 11 m to the left"). Each returns the new text and the
lines it touched. Comments and layout elsewhere in the file are left alone. No domain word: it knows
features and instances, never hills or houses. `via edit` exposes the same operations, so an agent
has every power the window has, and the test cases can cover them.

**Reader.** `engines/web` draws a build, as `engines/godot` does. A preview: it stops at the engine's
door and does not chase looks.

**Window.** Tools are data: each names a kind from a library and says which values its sliders set.
A user's library can then bring its own brush.

## Decisions to ratify

Each has my recommendation. "All as recommended" is a complete answer.

**1. Does via own an editor?** Today the charter says no, in two places, and the FAQ says it three
times. **Recommended: yes, with a limit.** Proposed wording:

> We own an editor that writes the text. A person and an agent use the same operations, and
> everything the window can do, `via edit` can do. It keeps no state of its own: close it, and the
> text is all there is. It is a preview of the build, not of the game's look.

"Not for: someone who wants an editor window" becomes "Not for: someone who wants to paint a
finished map". The FAQ changes to match, including "There is no brush".

**2. How do we stop it becoming a painted map?** This is the real risk. Two hundred strokes is a
painted map written in TOML, and it breaks "write intent, not results". **Recommended:** tools write
relations when they can (a house stands *on* a road, as in the demo); strokes are always the weakest
statement, so roads and buildings win; every stroke is a named thing a person can read, move or
delete. The test: after thirty edits, move the main road by one line, and everything still settles.
If that fails, we stop and rethink.

**3. Is the browser a supported target?** **Recommended: yes,** held to "same text, same bytes" like
the rest, with the comparison above run in CI. It needs no new kind of machine there.

**4. What about steps?** Houses laid by libraries come from Python steps, and a browser can't run
them. **Recommended:** the browser edition builds worlds without steps first, then uses step results
saved beside a world, which via already supports for steps you haven't trusted. When an edit makes a
saved result stale, the window says so. No Python in the page. *The saved-result route is untested in
a browser.*

**5. Who owns the place where two brush marks cross?** via warns, because for roads it matters.
**Recommended:** a path of the weakest tier gives way to everything, so it owes nobody a meeting and
isn't reported. I tried it: overlapping hills go quiet, crossing roads are still reported, and 1 of
1,085 worlds changes (`atlas` left out). *The cost:* a road kind that forgets to state its tier
counts as weakest, so it loses this warning too.

**6. Does the window also run against the installed `via`?** `via open WORLD` would show the same
window, on your own files, with the native compiler behind it: full speed, Python steps, every
library. Your ruling that only WebAssembly is valid was about the website demo, and this doesn't
reopen it. **Recommended: yes, as the last stage,** because it's what makes the editor useful for
real worlds. The session is designed so either can sit behind the window.

**7. Where does it live?** **Recommended:** `editor/` for the window, `engines/web` for the reader,
`www/` for the website (already in), all in the via repository. It brings TypeScript and Node into a Rust and
Python repository for the first time. The compiler must keep building without them.

## Stages

Each stage follows via's own order: chapter, cases, then code. Times are mine and rough; your review
time is extra. I overestimated the demo badly (2 to 4 hours said, about a quarter of an hour taken),
but here via's tests and reviews set the pace, not the writing.

| Stage | Done when | Time |
|---|---|---|
| **0. Ratify** | The seven decisions are answered and written as rulings | yours |
| **1. Session** | The file source and the session are in the engine. The search-and-replace script is gone. All test worlds agree between native, graph and browser | 1–2 h |
| **2. Edits** | `via edit` adds, changes, removes and places. Comments survive. An agent repeats the Play page's edits from the documents alone. Decision 5 is in. The slow function is fixed, with no byte changed | 1–2 h |
| **3. Reader and brushes** | `engines/web` draws five existing examples with nothing written for any one of them. `lib/brush` is an ordinary library | 1–2 h |
| **4. Window** | The Play page runs on the pieces above and its own shortcuts are deleted. The thirty-edits test of decision 2 passes. Checked in Safari, Firefox and on a real phone | 2–3 h |
| **5. Ready to land** | The editor and the Play page are on this branch with nothing patched. CI builds the website (done: the `www` job). Charter, README, FAQ and layer map agree with what exists. The owner decides how it lands | 1 h |
| **6. `via open`** | The same window on a world with Python steps | 2–3 h |

Stages 1 and 2 are worth having even if we stop there: agents get safe edits, and the compiler gets
a library form.

## Landing

1. The website is already in (`www/`, merged 2026-12-20); this branch only adds to it.
2. The Play pages go out first, as they are: a first cut on the unchanged engine (owner,
   2026-12-20). They are set up so the work below can go on under them: the worlds are read from
   the examples, the `www` job in CI runs the page on each change's own engine, and the site build
   says when the committed compiler is behind.
3. The engine stages land before the window (stage 4), so the page never depends on a patched
   compiler.
4. The private donor's material stays out of history. The Play page's worlds are the
   repository's own examples, read as they are when the site is built (text and models), so none
   is copied into the site. One built file is committed, `www/public/play/via.wasm`, the compiler
   for the browser, so the site's host builds with Node alone; it carries no folder name of the
   machine that made it.
5. Nothing is pushed until the owner says so.

## What could make this fail

- **The painted map** (decision 2). The most likely way to spoil via.
- **Large worlds.** An edit rebuilds everything, so a town would answer in seconds, not while you
  drag. The build graph can redo only what changed, but it uses threads, which a plain web page
  doesn't have. Not solved here; `via open` avoids it.
- **Upkeep.** An editor is never finished: undo, selection, touch, every browser. The limit in
  decision 1 is there to say no with.
- **Looks.** People will judge via by this window. The reader must be honest about being a preview.

## Not in this plan

Erosion in the browser, Python in the browser, porting the house library to Rust, accounts or saving
online, several people editing at once, and replacing Godot's editor.
