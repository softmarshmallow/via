# Installing Via

## Install with pip

Use a Python 3.11+ virtual environment. Install [libvia from PyPI](https://pypi.org/project/libvia/) to get the native compiler and Python SDK together.

```sh
python -m pip install libvia==1.0.0a3
python -c "import via; print(via.__version__, via.runtime_path())"
via --version
python -m via --version
```

For this alpha, pin `libvia==1.0.0a3` in your project dependencies. Pip resolves NumPy 1.26+
for the environment. Wheels are available for macOS 11+, Windows and Linux with glibc 2.28+,
each on x64 and ARM64. For other setups, see [portable archives](#portable-archives) or
[building from source](#building-from-source).

The `libvia` version identifies the Python package. Both CLI commands print the bundled
engine version. Use `python -m via` in place of `via` to select a particular interpreter.
The wheel uses the installing environment's Python and NumPy for steps. Existing explicit
program registrations and library paths take precedence. An empty `VIA_CONFIG_DIR` folder
and an unset `VIA_LIB` give you a clean profile.

### First build

Run these commands in an empty working directory. Keep edits in the copy so they survive
package upgrades.

```sh
python -c "import via, shutil; shutil.copytree(via.runtime_path() / 'examples/ford', 'examples/ford')"
via build examples/ford/world.toml --out build/ford
via check build/ford
via build examples/ford/world.toml --change downstream --against build/ford --out build/moved
via check build/moved
python examples/ford/plot.py build/ford build/moved build/ford.svg
```

Open `build/ford.svg` in a browser to compare the two plans. If you already have
`examples/ford` in a checkout or portable archive, skip the copy command.

Ford needs no additional models. The optional lint can report `protocol.untrusted_skipped`.
Review the step commands and code before granting [trust](../spec/protocol.md). See
`build/moved/changes.json` for the effect of moving the crossing.

### Export a static GLB

The exporter ships with `libvia` starting in 1.0.0a1. If you have 1.0.0a0, run
`python -m pip install --upgrade libvia==1.0.0a3`. Run the first build above,
then locate the script with the same interpreter.

On macOS or Linux, run

```sh
exporter=$(python -IB -c "import via; print(via.runtime_path() / 'engines/gltf/export.py')")
python -IB "$exporter" build/ford --out build/ford.glb
python -IB "$exporter" build/moved --out build/moved.glb
```

In PowerShell, run

```powershell
$exporter = python -IB -c "import via; print(via.runtime_path() / 'engines/gltf/export.py')"
python -IB "$exporter" build/ford --out build/ford.glb
python -IB "$exporter" build/moved --out build/moved.glb
```

The script takes `BUILD --out FILE.glb [--pack DIR]`. It reads model paths from the
build manifest. If you move the top-level pack, pass its new model directory with
`--pack`. Imported packs still use their own recorded roots. Success prints a JSON
summary with byte, instance, mesh and node counts. Exit codes are 0 for success,
1 for an export error and 2 for invalid arguments.

### Export an OpenUSD stage

This exporter is newer than 1.0.0a3. Until the next release, run it from the root of a source
checkout. Later wheels hold it at `engines/usd/export.py`, beside the glTF exporter,
and it takes the same arguments.

```sh
python3 engines/usd/export.py build/ford --out build/ford.usdc
```

The ending of the output file decides its form.

| Ending | Use |
|---|---|
| `.usdc` or `.usd` | Binary, the smallest and quickest to open. The ground, models and textures go to the folder `ford.usdc.parts` beside it, so move the two together. |
| `.usdz` | One file that holds the whole scene, for sending to someone. |
| `.usda` | Text, for reading or comparing a small world. Ford's is four times the size of the binary form. |

In Blender, choose **File → Import → Universal Scene Description**. Each placed thing arrives as
an instance of one shared model, with its Via name in the custom property `via:name`. Collision
shapes, paths, regions and named points are guides, which programs hide. Turn on **Guide** in the
import options to see them. Turn off **Set Material Blend** there, or EEVEE draws leaves that are
further back over nearer ones. Blender loads the whole file, in a time that grows with about the square
of the number of materials. So for a very large world [write one part as a file of its
own](../spec/usd.md#8-loading-a-part-of-a-world) and import that. The export itself needs about 3.5 GB
of memory for each million placed things.

Put your edits in a [layer of their own](../spec/usd.md#7-layers-on-top), not in the exported files,
which the next export replaces. If you saved an edit into one, or put a file of yours among them, the
export stops and names the file. The same thing keeps its path from one build to the next, so an edit
of the cottage still lands on the cottage after the ford moves. Such a layer
can move or paint a thing, hide a group, or put your own model in place of one of Via's. It is a
short text file. Blender opens the result, but it cannot write the layer for you.

You can also [load part of a world](../spec/usd.md#8-loading-a-part-of-a-world) or
[join several](../spec/usd.md#9-joining-and-choosing).

The [OpenUSD chapter](../spec/usd.md) lists what each part of a build becomes and what is left out.
Stages have been opened in Blender 5.3 and drawn with Apple's USD tools. Houdini, Omniverse, Unreal
and Unity have not been tried.

### Files in the wheel

`via.runtime_path()` returns a `pathlib.Path` for the installed package's `via/_runtime`
directory. The console commands locate these files automatically.

| Command or resource | Location under `via.runtime_path()` |
|---|---|
| `via` or `python -m via` | `bin/via` (`bin/via.exe` on Windows) |
| `via-terrain` worker | `bin/via-terrain` (`bin/via-terrain.exe` on Windows) |
| `via-cavern --help` | `tools/caverns/author.py` |
| Libraries and stock packs | `lib/` |
| Ford example | `examples/ford/` |
| [Static glTF exporter](#export-a-static-glb) (since 1.0.0a1) | `engines/gltf/export.py` |
| [OpenUSD exporter](#export-an-openusd-stage) (after 1.0.0a3) | `engines/usd/export.py` |
| [Godot reader](../engines/godot/README.md) | `integrations/godot/addons/via_loader/` |
| [Craft drawings](../examples/craft/USAGE.md) (since 1.0.0a3) | `examples/craft/` |
| Craft geometry program (since 1.0.0a3) | `bin/via-craft` (`bin/via-craft.exe` on Windows) |
| [Appearance drawings](../examples/appearance/USAGE.md) (since 1.0.0a3) | `examples/appearance/` |

### Make a prop offline

Two optional tools make props without a world. [Craft](../spec/craft.md) draws a model from
named parts. Copy its drawings and make the hand mill in an empty working directory.

```sh
python -c "import via, shutil; shutil.copytree(via.runtime_path() / 'examples/craft', 'craft')"
cd craft
python -m via.craft author.py build/mill
```

Open `build/mill/close.glb` in a glTF viewer and continue with the [drawing guide](../examples/craft/USAGE.md).

[Appearance](../spec/appearance.md) keeps a finish editable. It [measures a surface](sdk-workflow.md#measure-a-surface),
[sends the data to a studio](sdk-workflow.md#hand-off-data-to-a-material-artist)
and [paints wood](sdk-workflow.md#paint-a-wooden-face). None of this needs Craft or a world build.
Copy the [editable drawings](../examples/appearance/USAGE.md) to an empty working directory.
Only the drawings need Pillow.

```sh
uv pip install --python python "Pillow>=10.1"
python -IB -c "import shutil, via; shutil.copytree(via.runtime_path() / 'examples/appearance', 'appearance')"
python -B appearance/rail/rail.py teal
python -IB -m via pack check teal/pack.toml
```

See [replacing a complete group](sdk-workflow.md#select-a-complete-delivery)
and [rebuilding selected placements](sdk-workflow.md#rebuild-selected-finishes).

### Use the Godot reader

To install the reader in a Godot project, copy the entire `via_loader` directory into the
project's `addons/` directory. Keep that copy under version control. For package upgrades,
test the new version in a separate environment before switching projects that reference
its packs. To remove the wheel, run `python -m pip uninstall libvia` in its environment.

## Portable archives

Check [GitHub Releases](https://github.com/softmarshmallow/via/releases) for a file matching
your system. Replace `VERSION` with the release number. GitHub's automatic source archives
require a build. If a portable archive is unavailable, use [the source installer](#1-requirements)
or the [Windows and development instructions](#7-development-and-windows).

| System | Intel or AMD x64 | ARM64 |
|---|---|---|
| macOS | `via-vVERSION-macos-x64.tar.gz` | `via-vVERSION-macos-arm64.tar.gz` |
| Windows | `via-vVERSION-windows-x64.zip` | `via-vVERSION-windows-arm64.zip` |
| Linux with glibc | `via-vVERSION-linux-x64.tar.gz` | `via-vVERSION-linux-arm64.tar.gz` |

The CI targets are macOS 15, Windows Server 2025 x64, Windows 11 ARM64 and Ubuntu 24.04.
Check the release notes for verified systems. The Linux builds target glibc. The workflow
does not sign or notarize binaries, so your operating system may restrict them.

1. Download the matching archive and `SHA256SUMS` from the same release. Compare its entry
   with `shasum -a 256 FILE` on macOS, `sha256sum FILE` on Linux or
   `Get-FileHash FILE -Algorithm SHA256` in PowerShell. Stop on a mismatch.
2. Extract the whole archive into a writable directory. Keep `bin`, `lib`, `engines`, `runtime` and
   `via-distribution.json` together. Open a terminal in the extracted folder.
3. Run `export PATH="$PWD/bin:$PATH"` on macOS or Linux, or
   `$env:Path = "$PWD\bin;$env:Path"` in PowerShell. This sets the path for this session.
4. Run `via --version`, `via build examples/ford/world.toml --out build/ford` and
   `via check build/ford`. The optional untrusted lint may be skipped. See the included
   README for the downstream edit and GLB export with the bundled Python.

The archive and the source installer build worlds. Drawing with [Craft](../spec/craft.md) or
painting with [Appearance](../spec/appearance.md) needs the [wheel](#make-a-prop-offline).
The packs they write work with every installation.

Via embeds its SDK and locates the bundled Python, NumPy and terrain worker automatically.
Existing program registrations and explicit library paths still take precedence. For a clean
profile, point `VIA_CONFIG_DIR` at an empty directory and unset `VIA_LIB`. Only grant
[trust](../spec/protocol.md) after reviewing a world's code. To use the Godot loader, copy
`integrations/godot/addons/via_loader` into your project's `addons` directory.

For upgrades, extract a second folder and switch `PATH`. Keep the old version until you
rebuild projects that reference its packs. Switch back to roll back. To remove Via, save
edits inside the folder, remove it and remove its `PATH` entry. User settings and copies
of the loader in your projects are separate.

## Building from source

On macOS and Linux, `install.sh` puts the compiler, libraries and settings in one
directory, the **prefix**. Sections 1–5 apply to that installation. For a Windows
source build or a development checkout, follow [section 7](#7-development-and-windows).

## 1. Requirements

| Dependency | Purpose |
|---|---|
| [Rustup](https://rustup.rs) | Rustup reads the pinned compiler version in `rust-toolchain.toml`. Cargo builds the two binaries. |
| [uv](https://docs.astral.sh/uv/) or Python 3.11+ | The installer creates a Python environment with NumPy. You can also pass `--python PATH` to use an existing Python 3.11+ with NumPy. |
| [Godot](https://godotengine.org) (optional) | The loader is tested on Godot 4.7.2 with the Compatibility renderer. See `engines/godot/GODOT_VERSION`. |

The compiler supplies the Python SDK to each step. The first build may download
the Rust toolchain and dependencies. A managed Python environment also needs
access to Python and NumPy distributions or their local caches.

## 2. Install for your account

Run from the root of a clone or an extracted source archive.

```sh
git clone https://github.com/softmarshmallow/via
cd via
./install.sh
. "$HOME/.via/env.sh"
via --version
```

The default prefix is `~/.via`. To use a different one, pass `--prefix DIR`
and source `DIR/env.sh`. Use a new or empty directory outside the Via checkout.
You can add the line that sources `env.sh` to your shell profile.

Ford uses the built-in primitive pack. From the checkout root, make a fresh
copy of its source files and build twice. The first run may report a skipped
lint step. Review the step code before using `via trust` if you want it to run.
Neither build needs downloaded models.

```sh
(
    set -e
    mkdir -p "$HOME/worlds"
    world=$(mktemp -d "$HOME/worlds/ford.XXXXXXXX")
    cp -R examples/ford/world.toml examples/ford/changes examples/ford/packs "$world/"
    via build "$world/world.toml" --out "$world/base"
    via check "$world/base"
    via build "$world/world.toml" --change downstream --out "$world/moved"
    via check "$world/moved"
    printf 'Builds saved in %s\n' "$world"
)
```

Via finds installed libraries beside the binary. Unset `VIA_LIB` for an
isolated install. In a Git checkout the installer copies indexed library and
loader files with their working-tree contents, so a fork can edit existing
files and add new ones to the index. A clean source archive supplies the same
payload without Git. Changing step code can require a fresh trust decision.

## 3. Pin Via inside a project

From your project root, with `godot/project.godot` already present, run the
following commands. The submodule commit pins the compiler and loader together.

```sh
git submodule add https://github.com/softmarshmallow/via third_party/via
third_party/via/install.sh --prefix .via-tools --godot godot
. .via-tools/env.sh
```

Keep the copied `godot/addons/via_loader/` directory, including its hidden
ownership record, in version control with the submodule pointer. Enable
**via loader** in **Project → Project Settings → Plugins**. Each team member
runs `git submodule update --init` and the install command after checkout. The
prefix writes its own `.gitignore`.

### Update and recovery

Run the installer again with the same destinations and interpreter choice.
It checks the ownership records and file hashes before replacing managed files.
The prefix, the copied loader and the Via source must occupy disjoint paths.
Keep the loader in a real directory. Updates carry Godot-generated
`.uid` sidecars forward with their matching scripts and shaders. If a destination has local edits or belongs
to an older installer without a verifiable record, the installer stops. Keep the
old copy, install to a new prefix or move the old plugin outside the project,
then compare the copies and reapply the edits you need. Review the old
configuration before moving any settings. Let each new install ask for trust.

Updates preserve the prefix's configuration, trust decisions and managed
Python environment. Close the editor and stop builds while installing. The
installer prepares sibling directories, keeps previous copies during activation
and restores them on a failed command. After a hard interruption, inspect any
`.<name>.via-update` folder beside a destination. Save both copies before
restoring `previous` or retrying the installation.

## 4. Load a build

| Reader | Use |
|---|---|
| Godot | Load a build directory in full or stream chunks. In the editor, use **Project → Tools → Load via build…** to save a scene. |
| Static glTF | From a source install, run `python3 -IB "$HOME/.via/engines/gltf/export.py" BUILD --out world.glb` (adjust the prefix if needed). See also [wheel instructions](#export-a-static-glb). The exported scene omits streaming, incremental reload and the player map. |
| OpenUSD | Run `engines/usd/export.py` the same way with `--out world.usdc`. See [the forms it writes](#export-an-openusd-stage). |

A game can bind selected asset IDs to its own PackedScene resources with the Godot
project setting `via_loader/scene_bindings` or the loader's `scene_bindings` dictionary.
For a kit of individually editable parts, call `load_placements` and save the result with
`scene_import.gd`'s `save_scene`. Keep scenes with overrides in version control.
See [the Godot reader contract](../spec/build.md#151-godot-4-the-loader-enginesgodot).

## 5. Installed files and removal

| Path | Contents |
|---|---|
| `bin/via`, `bin/via-cavern` | Launchers for the compiler and the cavern authoring command |
| `libexec/`, `tools/` | Compiled programs and supporting tools |
| `engines/gltf/export.py`, `engines/usd/export.py` | Static GLB and OpenUSD exporters |
| `lib/` | Library steps, data and stock assets |
| `python/` | Managed Python environment, if created |
| `config/` | Program paths and trust settings. An explicit `VIA_CONFIG_DIR` overrides this at run time. |
| `env.sh` | Shell script for setting PATH |
| `LICENSE`, `ASSETS.md` | Software license and asset credits |

To uninstall, run `./install.sh --uninstall` with the same `--prefix DIR` if
you specified one. This removes the verified prefix, including its settings
and managed Python. Back up settings you wish to keep. An external interpreter,
the project's loader and your shell profile stay in place.

## 6. Distribution

See [pip installation](#install-with-pip) or [portable archives](#portable-archives) for setup and
[building and verifying a distribution](distribution.md) for the release process.
The source checkout includes additional authoring examples and tests.

## 7. Development and Windows

To test local compiler and SDK edits through the same installation as a
consumer, follow [local wheel development](distribution.md#local-wheel-development).
Keep the public pin and choose an isolated environment at setup. The
[Python host guide](sdk-workflow.md) covers checked builds and migration.

To use a checkout directly, keep the binaries in `target/release` and point
`VIA_LIB` at the checkout. From the repository root on macOS or Linux, run

```sh
cargo build --release --locked -p via-cli -p via-terrain -p via-craft
export VIA_LIB="$PWD/lib"
export PATH="$PWD/target/release:$PATH"
uv sync --project sdk/python --python 3.12
via config program python "$PWD/sdk/python/.venv/bin/python"
via config program via-terrain "$PWD/target/release/via-terrain"
```

In Windows PowerShell, run

```powershell
cargo build --release --locked -p via-cli -p via-terrain -p via-craft
$env:VIA_LIB = "$PWD\lib"
$env:Path = "$PWD\target\release;$env:Path"
uv sync --project sdk/python --python 3.12
via config program python "$PWD\sdk\python\.venv\Scripts\python.exe"
via config program via-terrain "$PWD\target\release\via-terrain.exe"
```

Use the corresponding absolute paths if you set a different Cargo target
directory. Without `VIA_CONFIG_DIR`, a development binary uses the account's
settings folder on each platform. Set that variable to a dedicated directory
to keep a checkout isolated.
