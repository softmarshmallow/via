# county

The town as a fill on simulated land (docs/plan.md M4; R8, R9, R11; composition.md 8 and 12). The
land is this world's: downs rising north from a bay, a river down a valley into it. The town is
`examples/quay`, built apart and imported by file (not a copy). It reads this land through `give`
(its `land`), so its streets and houses stand on the county's ground; its generate steps run in the
county's build (`town.step:streets`, `town.step:houses`). The road from the north edge ends at the
town's exit `town.gate` (R9).

| File | What |
|---|---|
| `world.toml` | Rank 0: the land (height formula, the river, the bay's water), `[import.town]` with `give = { land = "height" }`, the road to `town.gate`. |
| `layers/views.toml` | Rank 1, owner `views`: the views at the join and at the exit (composition.md 6.5). |
| `changes/move_town.toml` | The town moved 24 m east, 6 m north and turned 8 degrees west; nothing else is written, so the road and views follow. |
| `changes/forgotten_exit.toml` | Asks for the town's change `east_gate` and answers nothing: `import.exit_unanswered` with the line to write. |
| `expect.toml`, `measure.py` | The measures and their bands, with the protocol they were taken by. |

## Build

[Install Via](../../docs/install.md) and activate its `env.sh`. Run from the
checkout root with Python 3.11+ for measurements. Review the Python
steps listed by `via trust` before granting permission.

```sh
via trust examples/county/world.toml
via build examples/county/world.toml --out build/county --store build/county.store
via check build/county
python3 examples/county/measure.py build/county --check base

via build examples/county/world.toml --change examples/county/changes/move_town.toml \
    --against build/county --out build/county+move_town --store build/county.store
via check build/county+move_town
python3 examples/county/measure.py build/county+move_town \
    --run build/county+move_town.run.json
```

The edit moves the imported town 24 m east and 6 m north, then turns
it 8 degrees. Look for the county road meeting the relocated gate. The
run record counts which nodes ran again. Use a fresh store for that
comparison because rerunning the same pair can reuse earlier work. Append `--check move_town`
to the last command to compare with the recorded [bands](expect.toml).

To render a comparison, use Godot 4.7.2 with a display. Set `GODOT` if the
executable is outside PATH.

```sh
GODOT="${GODOT:-godot}" engines/godot/sheet.sh \
    --before build/county --after build/county+move_town \
    --out build/county-sheet
```

The original release build took about 15 s cold and 3.5 s with
unchanged inputs. Import preparation accounted for most of the second run.

## Known faults

- Only 2 of quay's 5 streets are laid on the county's land: the `lot_street` view stands on grass.
- The paving in `street_street` is visibly lumpy.
- The erosion step is not run on the county's land (skipped for the box).
- A road of the county's cannot be given to the town (given features, TODO From the M4 close).
