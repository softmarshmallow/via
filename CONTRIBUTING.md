# Contributing to Via

Start with the [development setup](docs/install.md#7-development-and-windows).
The [layer map](docs/layers.md) identifies the owner of each mechanism.
The [doctrine](docs/doctrine.md) records the principles and rulings that guide changes.
The compiler is written in Rust. Library steps communicate with it through the SDK
in a separate process.

For changes to packaging or program lookup, also [test an extracted distribution](docs/distribution.md).

## Local verification

From the checkout root, use the SDK Python environment described in the setup guide.

```sh
cargo fmt --all --check
cargo clippy --locked --workspace --all-targets -- -D warnings
cargo test --locked --workspace
cargo build --locked --release -p via-cli -p via-terrain -p via-craft
cargo test -p via-proto -- --include-ignored
sdk/python/.venv/bin/python tools/check_python.py
sdk/python/.venv/bin/python -m unittest discover -s tools/dist
cargo run -p xtask -- check
```

See the [conformance runner](tools/conformance/README.md) for a complete comparison.
CI runs on Linux x86-64 for pushes to main and pull requests. Manual runs add
the other five platform targets and compare records. For loader changes, run
the [headless and rendered checks](engines/godot/README.md#test-the-reader).

## How work is done

Every milestone of [`docs/plan.md`](docs/plan.md) ran in this order, and work after the first cut
keeps it.

1. **Chapter first.** The mechanism is written as a chapter in `spec/`, with a tiny example. A
   mechanism taken from literature or another tool names its source; one of our own says so.
2. **Conformance cases next.** Cases and vectors are written and fail before any code exists.
3. **Code last,** until they pass.
4. **The doctrine decides details.** A question nobody has time to review is answered from
   `docs/doctrine.md`. A new answer is written there as a ruling. Challenge a ruling there; do not
   work round it.
5. **Every request is recorded** as a row in `docs/challenges.md`, whether it fits or not
   (principle 13). Leaving one out is a decision written down with its reason.

## Engineering rules

- **Same text, same bytes** (R26). On macOS, Linux and Windows, for one engine version, at any
  thread count. Seeds are named and derived, never global. No iteration over an unordered map
  where the order reaches output. No reduction whose order follows thread scheduling. A
  nondeterminism bug is the highest priority.
- **CPU first.** The work is graphs, queues and geometry: irregular and branchy. Parallelism is
  across cores. A GPU may serve optional detail passes and rendering, never a decision in a build.
- **No AI inside the build.** No learned model runs in a build, and no model-made data is an input
  or an output of one. AI is welcome outside: writing documents, analysis, review.
- **Checks before a commit:** `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo test --workspace`.
  `cargo test --workspace` and `cargo run -p xtask -- check` also hold the ledger and the layers
  page (`docs/layers.md`, "Checks"). After adding a row, a kind or a crate, refresh their counted
  blocks with `python3 tools/ledger_check.py --write` and `python3 tools/layers_check.py --write`.
- **Commit style:** `type(scope): summary`.

## Architecture boundaries

- **No domain noun in core crates** (principle 5). Road, lake, room and their kin live in `lib/`
  as data. A deny-list test enforces it.
- **Library code imports only the SDK** (R19b). Our libraries reach the engine by the same door a
  user's step does. A test enforces it.
- **All maths goes through `via-num`** (R26), the one module that fixes how numbers are computed
  on every system. A test enforces it.
- **One way in: no second core.** The tree holds the core crates and libraries that reach a build
  through the step protocol. Code kept from before the rewrite is a utility, an archetype or a
  higher-level module that via includes, never a second core beside it: no document reader, store,
  maths, seed derivation or raster of its own. Today that is `crates/via-terrain` alone, the
  erosion program behind `lib/terrain` (`spec/protocol.md` 8, settled at the M7 cutover).
- **No non-finite value in a build** (R26). A NaN or an infinity is an error that names the
  formula, the place and the fix, never a stored value.
- **Never commit private material.** It lives only in the gitignored `spike/local/` folder (kept
  on disk when `spike/` was deleted at M7) and is never exported into fixtures. Search the tracked
  files for the private names before every commit.
