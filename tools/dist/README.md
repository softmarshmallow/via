# Via portable distribution

Keep this folder together. The compiler finds its libraries, Python runtime and terrain worker relative to its executable. No system Python, Rust toolchain or network connection is required to run the included example.

## First build

Open a terminal in the extracted folder. In a POSIX shell, run

```sh
export PATH="$PWD/bin:$PATH"
```

In Windows PowerShell, run

```powershell
$env:Path = "$PWD\bin;$env:Path"
```

Both shells can now build the example and move the crossing downstream.

```text
via --version
via build examples/ford/world.toml --out build/ford
via check build/ford
via build examples/ford/world.toml --change downstream --against build/ford --out build/moved
via check build/moved
```

The optional lint can report `protocol.untrusted_skipped`. Trusted steps run local programs with your permissions. Read the listed commands and code before granting trust. Installing Via grants no trust to a world.

## Export a static GLB

From the extracted folder on macOS or Linux, run

```sh
runtime/python/bin/python3.12 -IB engines/gltf/export.py build/ford --out build/ford.glb
```

In PowerShell, run

```powershell
.\runtime\python\python.exe -IB engines/gltf/export.py build/ford --out build/ford.glb
```

Add `--pack DIR` if you moved the top-level model directory. For OpenUSD, run `engines/usd/export.py` the same way with `--out build/ford.usdc`.

## Use with a project

Copy the Ford folder into a writable workspace before editing it. The compiler stores intermediate results in a .via folder beside the world. To use Godot, copy `integrations/godot/addons/via_loader` into the project's `addons` folder and enable the plugin. Save any local changes before replacing a previous copy.

The default step programs are private to this distribution. Your explicit program registrations and library overrides take precedence. Use a separate `VIA_CONFIG_DIR` and unset `VIA_LIB` for an isolated profile. Run `via-cavern --help` to inspect the cavern authoring tool.

## Updates and removal

Extract the next version beside this one. Switch the bin directory on PATH and rebuild your worlds before removing the old folder. Some builds reference the original library packs. To roll back, switch PATH back and rebuild with the previous version. To uninstall, save any work under this folder, remove it and undo its PATH entry. Project files, plugin copies and user settings live separately.

[Documentation](https://github.com/softmarshmallow/via/blob/main/docs/README.md) · [Releases](https://github.com/softmarshmallow/via/releases)

The distribution records the exact source revision and runtime versions in `via-distribution.json`. See LICENSE, ASSETS.md and THIRD_PARTY_NOTICES for credits and license files.
