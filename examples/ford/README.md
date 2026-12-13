# Move a crossing

[Install Via](../../docs/install.md) and start in an empty folder. Copy Ford from the installed package with the command below. If you already have `examples/ford`, skip this command and start in the folder that contains `examples/`.

```sh
python -c "import via, shutil; shutil.copytree(via.runtime_path() / 'examples/ford', 'examples/ford')"
```

Ford uses the built-in primitive pack. On a fresh profile the optional lint may be skipped. Build the same world twice, moving only the crossing in the second build.

```sh
via build examples/ford/world.toml --out build/ford
via check build/ford
via build examples/ford/world.toml --change downstream --against build/ford --out build/moved
via check build/moved
```

![Matched plan views from the compiler's feature and instance data](../../docs/reports/ford.svg)

Read [world.toml](world.toml) from `feature.beck` down. The stream is anchored. The crossing moves from 0.55 to 0.80 along its length. Both lane endpoints follow. The cottage keeps its offset from the west lane and turns toward it. The scatter rule still concentrates trees along the east lane.

| Build | Crossing east, north (m) | Cottage east, north (m) | Instances |
|---|---|---|---:|
| Base | 153.630, 115.480 | 92.531, 129.283 | 148 |
| Downstream | 155.734, 51.602 | 98.266, 89.948 | 144 |

Inspect `features.json` in either build and `changes.json` in the second. The plan reads the same features and placement arrays the loader consumes. It crops both worlds to the same area and uses symbols for the trees. To draw it with Python 3.11+ and NumPy, run the following command.

```sh
python examples/ford/plot.py build/ford build/moved build/ford.svg
```

For a 3D comparison, use the repository's sheet tool from the checkout root. With [Godot 4.7.2](../../engines/godot/README.md) installed and its executable set in `GODOT`, the four authored bookmarks provide a second check at eye level.

```sh
engines/godot/sheet.sh --before build/ford --after build/moved --out runs/ford \
    --option water=tag:water_level --option paths=kind:lane
```

## Try a different edit

Switch the pack using a file path. The crossing stays where it started. Check how much space the cottage needs.

```sh
via build examples/ford/world.toml --change examples/ford/changes/bigger.toml --against build/ford --out build/ford-large
via check build/ford-large
```

The `bad_*.toml` changes exercise diagnostics on purpose. Continue with [Glade](../glade/README.md) to replace a placement rule with a Python step.
