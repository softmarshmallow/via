# Portable distributions

A Via release has one archive per platform. The compiler embeds the matching Python SDK.
Each archive also contains the terrain worker, Python with NumPy, libraries, the cavern
launcher, Ford, the Godot loader and third-party notices. The [installation guide](install.md#portable-archives)
covers download checks, upgrades and rollback.

## Verify a local build

Start in a clean checkout with [the SDK environment](install.md#7-development-and-windows),
Git, curl and the pinned Rust toolchain. Use native tools. For example, on Apple silicon run

```sh
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_STRIP=debuginfo
cargo build --locked --release -p via-cli -p via-terrain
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

## Python SDK on PyPI

The [SDK workflow](../.github/workflows/release.yml) packages `libvia` separately.
Install `libvia` and use `import via`. Existing `viasdk` imports and the `python -m viasdk` launcher remain available.
The SDK version comes from [the module](../sdk/python/viasdk/__init__.py) and its major
version follows the step protocol. Via's portable archives already include their SDK.
Installing a wheel in a development environment leaves the compiler's copy unchanged.

Changes to the SDK on main and pull requests build a source archive, build the wheel
from that archive, and run the SDK tests with only the installed wheel and its locked
dependencies. The `libvia` workflow artifact contains both files. For a local rehearsal
on Linux or macOS with Git and uv, use an empty directory outside the checkout.

```sh
scratch=$(mktemp -d)
bash tools/dist/check_sdk.sh "$scratch"
ls "$scratch/dist"
```

Configure [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
for project `libvia`, owner `softmarshmallow`, repository `via`, workflow `release.yml`
and environment `release`. Use a pending publisher before the first upload. Restrict
the GitHub environment to tags matching `libvia-v*`. No PyPI token is needed.

To rehearse manually, leave `publish_version` blank. Only after approval for an exact
SDK version, select the existing `libvia-v<version>` tag in the Python SDK workflow and
enter the exact version without the tag prefix. The workflow checks the installed
version, tag name and commit. Only the isolated publish job can request an OIDC token.
It downloads the tested artifact by ID and publishes both files to PyPI.
Creating a tag alone does not publish the package. Native archive drafts remain separate.
