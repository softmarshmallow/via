# V3 · When a replacement has the same name

**A valid pack can still carry the wrong revision.** The current
[`via pack check`](../../../../../spec/assets.md#81-via-pack-check-pack)
rejected a missing close model. It accepted both the old pair and an
old close model paired with the newly permitted distant copy. The old
close image differed from the maker's later remap at 12,780 pixels.
Only the authoring job knew which revision the maker had requested.

![A cut removes a plate mark. A new edge rule restores only the wear strip. A replacement requires a location or an explicit choice.](comparison.png)

## What ordinary images handled

The hatch measures 200 × 100 × 8 mm. The maker placed a 64 × 26 mm
former plate mark 18 mm from the left and 70 mm from the top. A 32 mm
bottom cut removes it. A plain crop kept every surviving pixel including
the clipped scratch. Stretching the full image changed 47,926 of 54,400
pixels. To follow the edge, copy the 3 mm strip to its new location.
Only 2,400 pixels changed. Both ordinary results matched the scripted
edits at close and distant resolution. Neither needed repainting.

For the replacement the maker supplied the same painted ground with
its scratches. The name, positions, triangle indices and UVs were
identical. None established where the old plate belonged. Choosing
118 mm from the left or supplying one aligned mask gave identical GLBs
at both resolutions. Removing the mark deliberately looked exactly like
the incomplete preview without its label.

## What the rehearsal held

The [script](rehearse.py) moved each previous directory aside, wrote
real files and checked each new selection. The decisions below and exit
codes 0 and 2 belong to that script. Via checked the ordinary packs.

| Request | Current hatch files |
|---|---|
| First export with no match | Neither model. The report had no earlier revision. |
| Start, cut, follow edge, restore | Four complete pairs. No hold for a known loss. |
| Replace with B, then retry | Neither model on either attempt. Both reports referred to the restored pair. |
| Permit omission on B's distant copy for a missing location | One standalone distant GLB. Close and the dependent pair stayed held. See the [preview](preview.png) and [report](hold.json). |
| Give B two candidates, then replace with C and no candidates | Neither attempt inherited the permission. |
| Remap, supply mask, remove explicitly, undo | Four complete pairs. Undo restored both original GLBs and their pack byte for byte. |

All six incomplete jobs exited 2. Each of the 14 jobs finished a changed
independent badge. All 23 selected packs passed. The job rechecked 61
earlier files including 28 GLBs for changes. Without the selection check
a maker must track the requested revision for both copies and withhold a
dependent pack themselves. Fresh directories and an explicit list worked
here. This trial establishes no need for a new pack field.

## Replay and limits

Run `python3 -B docs/reports/appearance/a8/recovery/rehearse.py` at the
Via root with a built `target/release/via`. Each run creates a new folder
under `target/a8-recovery`. [Measurements](measurements.json) include
versions, inputs, file lists, hashes, reports and controls. A second
run matched all 78 files other than the timing record. The median
subprocess took 162.74 ms including Python startup and writes, excluding
pack checks and human work.

These are unlit RGB textures at 2 and 1 pixels per mm. The two copies use
the same mesh. The trial measures neither game rendering nor artist time.
The script rehearsed completed jobs only. Crash recovery, concurrent
readers and a future installed exporter remain untested.
