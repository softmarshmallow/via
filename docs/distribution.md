# Portable distributions

A Via release has one archive per platform. The compiler embeds the matching Python SDK.
Each archive also contains the terrain worker, Python with NumPy, libraries, the cavern
launcher, Ford, the static glTF and OpenUSD exporters, the Godot loader and third-party notices. The [installation guide](install.md#portable-archives)
covers download checks, upgrades and rollback.

## Verify a local build

Start in a clean checkout with [the SDK environment](install.md#7-development-and-windows),
Git, curl and the pinned Rust toolchain. Use native tools. For example, on Apple silicon run

```sh
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_STRIP=debuginfo
cargo fetch --locked --target aarch64-apple-darwin
cargo build --frozen --release -p via-cli -p via-terrain
py=sdk/python/.venv/bin/python
"$py" -m unittest discover -s tools/dist
"$py" tools/dist/package.py --os macos --arch aarch64 --out dist
"$py" tools/dist/smoke.py dist/via-v*-macos-arm64.tar.gz --godot "$(command -v godot)"
```

Use an empty output folder. Omit `--godot` to skip the optional reader check. Choose `linux`,
`macos` or `windows` and `aarch64` or `x86_64` to match the Rust host. Windows uses
`sdk/python/.venv/Scripts/python.exe` and writes a zip. The packaging tool records the
checkout's HEAD. It expects the release binaries from that same checkout.

The first build fetches the stripped CPython archive and notices from
[python-build-standalone](https://github.com/astral-sh/python-build-standalone) and the
matching wheel from the SDK lock. Pass `--cache DIR` to reuse downloads. Every input is
checked against its SHA-256 before extraction. When updating Python, review the six archive
digests and dependency licenses in [package.py](../tools/dist/package.py), the interpreter
paths in [the step protocol](../spec/protocol.md) and the Python ABI of each locked wheel.
A new dependency also needs notice review. Check `THIRD_PARTY_NOTICES` inside the result.

## Rehearse on GitHub

The [CI workflow](../.github/workflows/ci.yml) runs Linux x64 on changes to main and pull
requests. A manual rehearsal uses all six native runners. From this repository, run

```sh
gh workflow run ci.yml --ref main -f draft=false
```

Each runner tests its binaries, compares a Ford edit, checks the default trust boundary
and runs real Python and terrain steps from an extracted archive with an isolated profile.
Linux x64 also tests the packaged Godot loader. The aggregate job requires a complete set
of matching conformance records and verifies each archive's platform, version, commit and
runtime pins. It collects those same archives, `release.json` and `SHA256SUMS` in the
`via-distribution` workflow artifact. A rehearsal creates no tag or release.

## Prepare a draft

After a successful rehearsal and approval for a specific version, use an existing
`v<workspace version>` tag on the approved commit. Set `tag` to its full name and run

```sh
gh workflow run ci.yml --ref "$tag" -f draft=true
```

This reruns the entire matrix on the tag. The only job with write access downloads the
verified bundle by artifact ID, checks the sums and the remote tag's current commit, then
calls `gh release create --verify-tag --draft`. A branch, version mismatch, moved tag or
failed target blocks drafting. The workflow never creates tags or publishes releases.
If the draft exists, inspect it before retrying. Preserve any manually written release notes.

Before publication, check the six filenames against the installation table, download the
assets and validate `SHA256SUMS`, review OS support, notices, changes and known limitations,
and test installation on clean machines. Archives currently have no publisher signature
or Apple notarization. If signing is required, sign before smoke testing and computing
digests. Publish the reviewed draft separately only with approval for that exact version.

## Python wheels on PyPI

The [wheel workflow](../.github/workflows/release.yml) packages the native compiler,
terrain worker, offline Craft geometry program, libraries, Ford example, static glTF and OpenUSD exporters, Godot reader and Python SDK together. The
`libvia` package uses the installing interpreter and declares NumPy as a dependency.
The [package version](../sdk/python/viasdk/__init__.py) follows the step protocol.
The [engine version](../Cargo.toml) in each runtime marker matches `via --version`.

The bundled SDK is part of a step's key. After changing the SDK or its version, rebuild `via`
and refresh [Basin's saved result](../examples/basin/README.md) from a profile that trusts it.
Only the recorded digests in `result.json` should change.

```sh
via step commit examples/basin/world.toml
```

CI builds Basin from this result without trust and stops if it is stale.

Publish only the six `py3-none-<platform>` wheels. The native tools run as separate
processes, so one wheel per platform works across supported Python versions.
An SDK-only source archive would leave users without a compiler. The
[portable archives](install.md#portable-archives) also supply Python and NumPy.

Each runner builds all three programs, packages the tracked inputs, installs its wheel
into a fresh environment using its declared dependencies and runs the SDK tests,
a Ford edit, trust checks and both workers. The verifier collects all six artifacts,
checks filenames, wheel metadata, executable permissions and engine revisions,
and compares the tracked runtime and SDK files to the checkout byte for byte.

The [Appearance tests](../sdk/python/tests/test_appearance.py) use
[`via.library("appearance.measure")`](sdk-workflow.md#measure-a-surface),
[`via.library("appearance.transfer")`](sdk-workflow.md#hand-off-data-to-a-material-artist),
[`via.library("appearance.painted_wood")`](sdk-workflow.md#paint-a-wooden-face),
[`via.library("appearance.recovery")`](sdk-workflow.md#review-an-uncertain-replacement),
[`via.library("appearance.delivery")`](sdk-workflow.md#select-a-complete-delivery)
and [`via.library("appearance.placement")`](sdk-workflow.md#rebuild-selected-finishes).
After checking the base installation, wheel smoke adds Pillow and runs
[all 70 vectors](../tools/check_appearance.py). The checkout supplies assertions
and TOML fixtures. The installed package supplies the SDK, authoring libraries,
drawings, original art and native programs. The [wheel inventory](../tools/dist/package.py)
includes only the named Appearance examples, artwork and instructions.
Generated images, local stores and optional models are excluded. See the
[installed results](reports/appearance/19/README.md#17--install-and-hand-off).

The wheel includes [Craft](../spec/craft.md). Only the wheel carries its
editable drawings. The inventory in [package.py](../tools/dist/package.py)
selects the Python files, original finish images, counter, viewer and
[instructions](../examples/craft/USAGE.md). Previews and generated models
stay outside the wheel. Godot is optional for viewing. The wheel includes
the native `via-craft` executable for cuts and triangle queries. The installer
needs neither Rust nor a modelling application. The smoke test runs the
installed gallery including the edits and rejections. A [separate check](../spec/craft.md#6-offline-geometry)
compares the same program on native and WASI targets.

The wheel smoke test also runs the Bellport and surface review Python
tests in isolated copies. This includes spatial edits, Saffron Passage
and the slipway. Use the example guides for actual builds and Godot walks.

Both archive and wheel smoke tests run the [installed exporter](install.md#export-a-static-glb)
on the checked Ford builds. They copy only the Court and linear-spans fixture inputs
into scratch and trust their reviewed library steps in a temporary profile. The
[GLB checks](../tools/dist/smoke_gltf.py) cover structure, root identity, frame,
placement IDs, pack relocation, fitted rails, sagging wires, gaps and child pack
resolution. A separate source process must reproduce each installed GLB exactly
from the same checked build. The smoke tests never substitute a checkout exporter
for a missing installed file.

To rehearse from a checkout on macOS or Linux with Git, Rust and uv, run

```sh
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_STRIP=debuginfo
if [ "$(uname -s)" = Linux ]; then
  bash tools/dist/build_manylinux.sh "$(uname -m)"
else
  cargo fetch --locked --target "$(rustc -vV | sed -n 's/^host: //p')"
  MACOSX_DEPLOYMENT_TARGET=11.0 cargo build --frozen --release -p via-cli -p via-terrain -p via-craft
fi
out=$(mktemp -d)
uv run --no-project --python 3.12 python tools/dist/build_wheel.py "$out"
uv run --no-project --python 3.12 python tools/dist/smoke_wheel.py "$out"/*.whl
```

Linux builds use Docker and a pinned manylinux 2.28 image for the native architecture.
The packaging script checks the digests of both inspected ELF files. On Windows,
run `cargo fetch --locked --target <host>` with the host triple from `rustc -vV` before
the native release build. Then run the same two Python tools with Python 3.12,
passing the wheel's full path to the second command.

Configure [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
for project `libvia`, owner `softmarshmallow`, repository `via`, workflow `release.yml`
and environment `release`. Use a pending publisher before the first upload. Restrict
the GitHub environment to tags matching `libvia-v*`. No PyPI token is needed.

To rehearse manually, leave `publish_version` blank. Only after approval for an exact
SDK version, select the existing `libvia-v<version>` tag in the libvia wheels workflow and
enter the exact version without the tag prefix. The workflow checks the installed
version, tag name and commit. Only the isolated publish job can request an OIDC token.
It downloads the tested artifact by ID and publishes the six wheels to PyPI.
Creating a tag alone does not publish the package. Native archive drafts remain separate.

## Local wheel development

Use `tools/dist/dev.py` from the checkout with Python 3.12 and uv. A development
build compiles all three programs, checks the actual package inventory and marks the
wheel as local. It fails on an unselected new SDK or runtime input. Review and
pass each one with `--include path/relative/to/checkout`. This never changes the
Git index. The ordinary release commands above keep their tracked inventory.

Craft drawings ship by file pattern. Appearance drawings ship by exact name, so
that private art beside them stays out of the wheel. The build stops on a new file
next to a listed one. Add it to `APPEARANCE_FILES` in `tools/dist/package.py` or
move it away. The portable archive carries neither set.

```sh
work=$(mktemp -d)
py="$PWD/sdk/python/.venv/bin/python"
dev="$PWD/tools/dist/dev.py"
"$py" "$dev" setup "$work/public"
"$py" "$dev" build "$work/candidate"
"$py" "$dev" setup "$work/local" --wheel "$work/candidate"/*.whl
"$py" "$dev" verify "$work/local"
```

Use a fresh directory per build and per installation. Keep the wheel with
its environment. To switch, select the environment at launch. For example,
from a consumer directory containing a copy of Ford, run the same command
against each environment.

```sh
for env in public local public; do
  "$py" "$dev" run "$work/$env" -- sh -ec '
    python -IB -m via build ford/world.toml --out base --store "$VIA_DEV_STORE"
    via check base'
done
```

Setup defaults to libvia 1.0.0a3. Only install reviewed wheels. Verification
checks for accidental mixing, it does not authenticate a publisher. It runs
a small reviewed worker with disposable trust and compares its interpreter
and the carried files with the host. The worker's SDK has everything in the wheel's
except [`via/craft`](../spec/craft.md#5-delivery-and-cases). Run checks the installation again,
selects the same interpreter for child processes and sets a clean Via
configuration. It also checks the cached SDK copy if the compiler has
already unpacked one. If that copy is damaged, set up under a new parent
directory to start with a clean store.

`dev.py run` supplies `VIA_DEV_STORE` to the child. The consumer must pass
it as `--store "$VIA_DEV_STORE"` inside that child shell, or use
`store=os.environ["VIA_DEV_STORE"]` in `via.host.build` where available.
Without that argument both build paths use the ordinary `.via/store` beside
the world, even when switching wheels. Run also sets `PYTHONSAFEPATH`, so that no file in the
current folder can stand in for the wheel. A Craft or Appearance drawing imports the file
beside it. Start the child shell with `unset PYTHONSAFEPATH` to follow either `USAGE.md`.
The supplied local store is scoped by input fingerprint,
including the three programs, build options, SDK, libraries, examples and loader.
The wheel SHA-256 identifies the archive separately. Rebuilding source creates
a separate artifact, so select it with a new setup. No version bump is needed.

For an automated comparison, run these commands from the checkout root in
the shell used for setup. The script copies installed Ford to a temporary
directory, runs the downstream edit, compares a warm repeat with an empty
store and verifies byte equality after restoring the base GLB.

```sh
for env in public local public; do
  "$py" "$dev" run "$work/$env" -- python -IB tools/dist/check_dev.py
done
time "$py" tools/dist/smoke_wheel.py "$work/candidate"/*.whl
```

To exercise an actual edit in a disposable checkout, change the cottage
offset in `examples/ford/world.toml` from 12 to 14. Put a new `probe.py` in
each of `sdk/python/viasdk` and `lib/review`, and add a constant to
`sdk/python/viasdk/__init__.py`. The first build must list both omissions.
Repeat in a fresh folder with `--include sdk/python/viasdk/probe.py
--include lib/review/probe.py`. Setup must succeed, including the byte
comparison against the SDK used by the worker. The new base ID and GLB
digest should differ. Restore the disposable inputs, build again and
compare with the original. A changed installed module or executable must
stop `run` before any consumer command starts. When testing an older
binary with newer files, compare the carried SDK using the same worker
probe. An import alone cannot detect this mismatch.
