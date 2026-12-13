# Build from a heightmap

![Hills and a lake calculated from the input images](../../docs/reports/relief.jpg)

The [source world](world.toml) combines a 16-bit survey with a painted mask and a local height stamp. A fill step finds the waterline. Compare the same survey at 8 bits, keeping the elevation range fixed.

Run from the checkout root after [installation](../../docs/install.md). Review the steps before granting trust.

```sh
w=examples/relief/world.toml
change=examples/relief/changes/coarse.toml
via trust "$w"
via build "$w" --out build/relief
via check build/relief
via trust "$w" --change "$change"
via build "$w" --change "$change" --against build/relief --out build/relief-coarse
via check build/relief-coarse
via explain field.file_coarse
```

The 8-bit input spans 66 m in 255 intervals, about 26 cm per level. Expect `field.file_coarse`. Look along a gentle slope for terraces. Next, [move the hollow](changes/moved_hollow.toml) to change the shoreline while retaining the original survey.
