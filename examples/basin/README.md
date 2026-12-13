# Open a landscape without running its erosion model

[The world](world.toml) defines a spring, a lake and a haven. A committed [terrain result](layers/gen/terrain/result.json) records the inputs to the model and its output files. Run from the checkout root after [installation](../../docs/install.md).

```sh
via build examples/basin/world.toml --out build/basin
via check build/basin
```

On a fresh profile, expect `protocol.untrusted_result` for the saved result and a skipped lint. Via checks the saved data before using it. A changed step or input can invalidate that result.

## Recompute locally

The installer configures the terrain executable. For a development build, set its absolute path as shown in [world.toml](world.toml). Review the programs listed by the trust prompt and grant trust only if you intend to run them.

```sh
via trust examples/basin/world.toml
via build examples/basin/world.toml --rerun-step terrain --against build/basin --out build/basin-local
via check build/basin-local
```

Compare the fields and `diagnostics.json`. The [historical measurements](expect.toml) record three differences from the original reference ranges for two ground heights and the movement of the river mouth. These are separate from the integrity check on the saved result. To update a shared example after a deliberate change, review the new build before using [step commit](../../spec/protocol.md).
