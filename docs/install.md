# Installing Via

Build Via from a clone or a source archive. On macOS and Linux, `install.sh` puts
the compiler, libraries and settings in one directory, the **prefix**. For Windows
or a development checkout, follow [section 7](#7-development-and-windows).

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
| Static glTF | From the checkout, run `python3 engines/gltf/export.py BUILD --out world.glb`. The exported scene omits streaming, incremental reload and the player map. |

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

The supported distribution is source. The SDK is embedded in Via. The project
does not currently publish prebuilt binaries, crates or Python packages.
Use the static glTF export for Unreal.

## 7. Development and Windows

To use a checkout directly, keep the binaries in `target/release` and point
`VIA_LIB` at the checkout. From the repository root on macOS or Linux, run

```sh
cargo build --release --locked -p via-cli -p via-terrain
export VIA_LIB="$PWD/lib"
export PATH="$PWD/target/release:$PATH"
uv sync --project sdk/python --python 3.12
via config program python "$PWD/sdk/python/.venv/bin/python"
via config program via-terrain "$PWD/target/release/via-terrain"
```

In Windows PowerShell, run

```powershell
cargo build --release --locked -p via-cli -p via-terrain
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
