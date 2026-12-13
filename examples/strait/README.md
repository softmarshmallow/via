# strait

Two islands built apart, joined across a strait (docs/plan.md, M4; R8 to R11, spec/composition.md).
Rebuilt from the spike's `strait` in the v1 vocabulary: the spike placed `[[part]]`s with an
`apron` falloff and a bridge between `a.quay_road.end` and `b.landing.start`; here each island is
an `[import.<id>]`, placed by `at` and `face`, sharing `datum = "sea"`, its ground blended in by a
formula that reads the island's own height, and the crossing is a ferry between two slipways that
each island declares as an exit.

| File | What |
|---|---|
| `world.toml` | Layer `world`: the strait's sea bed, water and paint, `[import.a]`, `[import.b]` (B turned, `face = 90`), the light. |
| `layers/crossing.toml` | Layer `crossing` (rank 1, above the imports, composition.md 6.5): the ferry `a.slip` to `b.slip`, and twelve views (two brought from the islands). |
| `a/`, `b/` | The islands: each its own world with `world.toml` and `changes/`, built alone. |
| `changes/` | `move_b` (B moved and turned to 80 degrees), `harbour` (asks for A's own change `changes/harbour.toml` by path), `forgotten_exit` (asks for A's `second_slip`, an exit nobody answers). |
| `expect.toml`, `measure.py` | The measures, with protocol. |

## Build

Run from the checkout root after [development setup](../../docs/install.md#7-development-and-windows).
Build both islands separately to compare their heights with the composed map. The final
sheet is optional and needs [Godot](../../engines/godot/README.md) with a display.

```sh
export VIA_LIB="$PWD/lib"
via build examples/strait/a/world.toml --out build/strait_a
via build examples/strait/b/world.toml --out build/strait_b
via build examples/strait/world.toml --out build/strait
sdk/python/.venv/bin/python examples/strait/measure.py build/strait \
    --alone a=build/strait_a --alone b=build/strait_b --check base
via build examples/strait/world.toml --change examples/strait/changes/move_b.toml \
    --against build/strait --out build/strait+move_b
sdk/python/.venv/bin/python examples/strait/measure.py build/strait+move_b \
    --run build/strait+move_b.run.json --alone a=build/strait_a --alone b=build/strait_b --check move_b
engines/godot/sheet.sh --before build/strait --after build/strait+move_b \
    --out review/strait --option water=tag:water_level
```

## Known faults (2026-11-16, walked on the move_b sheet)

- **Resolved.** The original walk showed sand on both islands. The [base check](expect.toml)
  now verifies that earth, grass, meadow, rock and sand all reach the parent manifest.
- Each slipway reads as a square sand platform with a 2:1 face into the water: the kind is a
  point with no direction, so it cannot lay a ramp down into the sea (`lib/ways` `slipway`).
- A change inside an island re-runs all 180 field chunks of the strait, and a move of B does too:
  no `brought` node per chunk yet (composition.md 12).
