# Where should the trees grow?

Build the clearing, then compare two independent changes from the same base. [Install Via](../../docs/install.md) and run from the checkout root. Read the code listed by each trust prompt before approving. The second variant uses a [Python generator](../../lib/vegetation/clumps.py).

```sh
w=examples/glade/world.toml
via trust "$w"
via build "$w" --out build/glade
via check build/glade
for edit in by_cause by_step; do
    change="examples/glade/changes/$edit.toml"
    via trust "$w" --change "$change"
    via build "$w" --change "$change" --against build/glade --out "build/glade-$edit"
    via check "build/glade-$edit"
done
```

| [Group by surroundings](changes/by_cause.toml) | [Generate groves in a step](changes/by_step.toml) |
|---|---|
| ![Scatter using neighbouring trees and terrain](../../docs/reports/glade-by_cause.jpg) | ![Generated clumps in the same clearing](../../docs/reports/glade-by_step.jpg) |

The [base planting](planting.toml) spreads trees over the available ground. On the left, tree groups attract bushes and the slope affects cover. On the right, the step takes over tree placement. Compare the open ground by the lane and the outer edges of the woods. The builds contain 667 and 724 instances respectively, including other plants and rocks.

The [measurement file](expect.toml) lists the full set of comparisons. [The village project](../example/README.md) adds a local library and its own checks.
