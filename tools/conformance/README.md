# Conformance runner

The runner checks [conformance cases](../../spec/cases/) through the CLI. It uses Python 3.12
and NumPy 2.3. The [conformance specification](../../spec/conformance.md) defines the case
format and the checks applied to every case.

## Run the M7 suite

Start at the repository root with Rust and uv installed. Keep Cargo's default `target/`
location because the terrain cases refer to both debug and release builds of `via-terrain`.

```sh
cargo build --locked -p via-cli -p via-terrain
cargo build --locked --release -p via-cli -p via-terrain
uv run --project tools/conformance python -m via_conformance run \
  --via target/release/via --test-via target/debug/via \
  --milestone 7 --jobs 2 --record records
```

On Windows, append `.exe` to both Via paths. Cases that set any `VIA_TEST_*` variable use
`--test-via` for the entire case. All other cases use `--via`. Omitting `--test-via` runs
both groups with the same binary. Explicit paths bypass the default binary's freshness check,
so rebuild after source changes.

`--record records` writes `records/<os>-<arch>.json`. Compare records from the same milestone
and case selection. A successful run has no failures or errors. Pending cases are reported
separately and do not count as passes.

## Focused checks

```sh
uv run --project tools/conformance python -m via_conformance run \
  --via target/release/via --test-via target/debug/via \
  --milestone 7 --chapter build --case c21_failed_build
uv run --project tools/conformance python -m via_conformance compare records/macos-aarch64.json records/linux-x86_64.json
uv run --project tools/conformance python -m via_conformance list
uv run --project tools/conformance python -m via_conformance.fixtures --check
uv run --project tools/conformance python -m unittest discover -s tools/conformance/tests
```

### Check the libraries in an installed wheel

The runner sets `VIA_LIB` to the checkout's libraries in each case. An
installed wheel also ships those libraries. When both are present, the
checkout takes precedence and `doc.include_shadowed` can fail an exact
diagnostic comparison. To exercise only the installed libraries, use a
temporary launcher alongside a [development install](../../docs/distribution.md#local-wheel-development).
For example, in a POSIX shell with the environment at `$work/local`, run

```sh
cat > "$work/installed-via" <<'SH'
#!/bin/sh
unset VIA_LIB
exec "$(dirname "$0")/local/bin/via" "$@"
SH
chmod +x "$work/installed-via"
uv run --project tools/conformance python -m via_conformance run \
  --via "$work/installed-via" --milestone 7 --chapter authority --case road_sections
```

The case's explicit library arguments, temporary profile and reviewed steps
are unchanged. Use the checkout binaries above for the full M7 suite.

## Runner details

- **Outcomes** are `pass`, `fail`, `pending` and `error` (`conformance.md` 6). A failed case's
  working folder is kept and its path printed.
- **Checks added to every case** (U1 to U8, `conformance.md` 5) need no line in a `case.toml`.
  U2 checks core codes against `spec/diagnostics.toml`, U8 the build format against `spec/usd.md`.
- **The ford world** is `examples/ford/`, which every ford case copies into its working folder
  (`[copy.ford] from = "examples/ford"`, `to = "."`). `via_conformance/fixtures.py` checks that
  folder byte for byte against `docs/plan.md` and `spec/assets.md` 6.2 (`--check`). Edit the
  documents, then run `uv run --project tools/conformance python -m via_conformance.fixtures` to rewrite it.
- **Self-tests** drive `tests/fake_via.py`, a fake binary that is honest by default and breaks one
  rule on request (`FAKE_VIA=threads`, `incremental`, `abspath`, ...), so each check is seen both
  to pass and to fail. A `--via` ending in `.py` runs under the runner's own Python, so the
  fake binary needs no `#!` line and the self-tests run on Windows too.
- **The raw worker** is `raw_worker.py` (`conformance.md` 3.7): a step program that speaks
  `via-step-1` without the SDK and breaks one rule on request (`when_unserved`,
  `message_too_large`, `blob_digest`, `blob_header`, `slow_exit`). Cases copy it in as
  `steps/raw.py`, with `via_conformance/blake3.py` beside it when the fault names a blob.
- **BLAKE3** is `via_conformance/blake3.py`, a pure-Python copy of the reference algorithm, for the
  `id_rule` check, `rerecord` and the raw worker; `python -m via_conformance.blake3 FILE` prints a
  digest as `b3sum` does.
