# Follow a valley through a seed change

![The road, stream valley and wooded hillside](../../docs/reports/massif.jpg)

The [world](world.toml) starts from seed 23. The land step produces a stream. The road follows the valley and the dressing layer adds trees and fallen rock. A [project lint](tools/homes.py) checks whether the homes are close enough to a road.

From the checkout root with [Via installed](../../docs/install.md), review the listed programs and code before allowing them to run.

```sh
w=examples/massif/world.toml
change=examples/massif/changes/new_seed.toml
via trust "$w"
via build "$w" --out build/massif
via check build/massif
via trust "$w" --change "$change"
via build "$w" --change "$change" --against build/massif --out build/massif-24
via check build/massif-24
```

Seed 24 exposes two issues. The cottage overlaps a reserved area and the high barn lies about 123.5 m from the road, beyond the project's 30 m limit. Inspect `diagnostics.json` and `changes.json` in the second build. The directory is valid even when a placement deserves review. See [the measurements](expect.toml) for other edits.
