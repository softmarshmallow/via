#!/bin/sh
# Run the reader tests in a fresh output directory. Pass --headless to omit GPU tests.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
REPO=$(cd "$ROOT/../.." && pwd)
GODOT=${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}
PYTHON=${PYTHON:-python3}
case "$#:${1:-}" in
  0:|1:--headless) ;;
  *) echo "usage: $0 [--headless]" >&2; exit 2 ;;
esac
want=$(cat "$ROOT/GODOT_VERSION")
case "$("$GODOT" --version)" in
  "$want"*) ;;
  *) echo "Set GODOT to Godot $want." >&2; exit 2 ;;
esac
via=${VIA:-"$REPO/target/debug/via"}
if [ -z "${VIA:-}" ] && [ ! -x "$via" ]; then via="$REPO/target/release/via"; fi
via=$(command -v "$via") || { echo "Set VIA to a built Via CLI." >&2; exit 2; }
case "$via" in /*) ;; *) via="$PWD/$via" ;; esac
PYTHON=$("$PYTHON" -c 'import sys, numpy; print(sys.executable)') || exit 2
out_base=${GODOT_TESTS_OUT:-"$HERE/out"}
mkdir -p "$out_base" || exit 1
OUT=$(cd "$out_base" && mktemp -d "$PWD/reader.XXXXXXXX") || exit 1
export GODOT GODOT_TESTS_OUT="$OUT"
echo "Reader results in $OUT"
fail=0
step() { echo "== $1"; }
quiet() {
  out=$("$@"); s=$?
  printf '%s\n' "$out" | grep -v "^ok"
  return $s
}

# Godot may return success and print PASS after an engine or GDScript error.
# The adoption test deliberately emits diagnostics for rejected writes.
check_script() {
  expected=$1
  shift
  output=$("$GODOT" --path "$ROOT" --rendering-method gl_compatibility --audio-driver Dummy "$@" 2>&1)
  status=$?
  errors=$(printf '%s\n' "$output" | grep -E '^(ERROR:|SCRIPT ERROR:|FAIL)')
  case " $* " in
    *" res://tests/test_scene_bindings.gd "*)
      errors=$(printf '%s\n' "$errors" | grep -Ev '^ERROR: via loader: (.*authored\.tscn is not an import|legacy scene .*legacy\.tscn.*re-import build|legacy node NewGenerated |ambiguous import markers .*conflict\.tscn|unsupported scene import version .*legacy\.tscn)') ;;
  esac
  if [ "$status" -ne 0 ] || [ -n "$errors" ] || { [ -n "$expected" ] && ! printf '%s\n' "$output" | grep -Fxq "$expected"; }; then
    printf '%s\n' "$output"
    echo "FAIL $* (exit $status)"
    fail=1
  else
    printf '%s\n' "$output" | grep -E '^(PASS|bound scene streaming:|ok +water )'
  fi
}

step "fixture builds match their generator"
"$PYTHON" "$HERE/make_fixture.py" --check || fail=1

step "placement identity from a physics hit"
check_script "PASS: placement identity from physics hits" --headless --fixed-fps 60 --script res://tests/test_placement_hit.gd

step "native scene bindings and saved overrides"
check_script "PASS: native scene bindings and reimport" --headless --script res://tests/test_scene_bindings.gd

step "native scenes in streamed chunks"
check_script "bound scene streaming: 0 failure(s)" --headless --script res://tests/test_scene_binding_stream.gd

step "model mesh collision: whole and streamed loads, both sides and a walkable opening (headless)"
check_script "PASS: 0 check(s) failed" --headless --script res://tests/test_model_collision.gd

step "kind surfaces: cut terrain, floor meshes, the walker on a floor (headless)"
"$PYTHON" "$HERE/make_floor_fixture.py" "$OUT/floor_build" || fail=1
check_script "PASS: 0 check(s) failed" --headless --script res://tests/test_floor.gd -- --build "$OUT/floor_build"

step "far layer: posts 8 m apart, skirts, far water, instances by bands, far meshes (headless)"
check_script "PASS: 0 check(s) failed" --headless --script res://tests/test_far.gd -- --build "$HERE/fixture_build" --water tag:water_level --meshes "$OUT/floor_build"

step "streaming: content once, a long walk loading and unloading chunks, load-unload-load (headless)"
# fixture_build is 96 m by 80 m in four 64 m chunks: a 5 m load radius (unloading past 69 m) makes
# the walk unload some, and is past the 4 m guard, so a walk loading one chunk a frame never stalls
check_script "PASS: 0 check(s) failed" --headless --fixed-fps 60 --script res://tests/test_stream.gd -- --build "$HERE/fixture_build" --radius 5
check_script "PASS: 0 check(s) failed" --headless --fixed-fps 60 --script res://tests/test_stream.gd -- --build "$HERE/fixture_build" --radius 5 --frames

step "streamed walks against whole walks, wading: reproducible, same outcome and blocker, stop within two frames' pace (headless)"
check_script "PASS: 0 check(s) failed" --headless --script res://tests/test_stream_walks.gd -- --build "$HERE/fixture_build" --radius 5 --water tag:water_level

step "reload after a rebuild: kept and made again by chunk digest (headless; the ford's move changes 3 of the 4 chunks' digests)"
check_script "PASS: 0 check(s) failed" --headless --script res://tests/test_reload.gd -- --before "$HERE/fixture_build" --after "$HERE/fixture_build+downstream" --radius 5 --mixed

step "minimap: station's player map read, turned with the walker, per floor (headless; fixture_map is station's export)"
check_script "PASS: 0 check(s) failed" --headless --script res://tests/test_minimap.gd -- --build "$HERE/fixture_map"

step "glTF model normals, tangents and mirrored transforms"
study=$(PYTHONPATH="$REPO/lib" "$PYTHON" -B "$REPO/examples/vegetation/material_study.py" --out "$OUT/materials" --source-only) || exit 1
check_script "PASS: model normal maps" --headless --script res://tests/test_model_normal_map.gd -- "$study/swatches/material_swatches.glb"

step "linear spans, physics and reimport"
# Trust the fixture in an isolated profile and keep build caches out of the checkout.
export VIA_CONFIG_DIR="$OUT/config"
spans="$OUT/spans"
mkdir "$spans" || exit 1
for file in world.toml pack.toml rail.gltf; do
  cp "$REPO/examples/linear-spans/$file" "$spans/" || exit 1
done
"$via" config program python "$PYTHON" || exit 1
"$via" trust "$spans/world.toml" --lib "$REPO/lib" --sdk "$REPO/sdk/python" --yes || exit 1
"$via" build "$spans/world.toml" --lib "$REPO/lib" --sdk "$REPO/sdk/python" --out "$OUT/base" || exit 1
"$via" build "$spans/world.toml" --lib "$REPO/lib" --sdk "$REPO/sdk/python" --change raise_b --out "$OUT/raised" || exit 1
check_script "PASS: linear span source, collision, streaming, wire and reimport" --headless \
  --script res://tests/test_linear_spans.gd -- "$OUT/base" "$OUT/raised" "$OUT/assembly.tscn"

if [ "${1:-}" = "--headless" ]; then
  [ $fail -eq 0 ] && echo "PASS: Godot headless reader suite" || echo "FAIL: Godot headless reader suite"
  exit $fail
fi

step "loader"
check_script "PASS: 0 check(s) failed" --script res://tests/test_loader.gd

step "walker and hand-edit marks"
check_script "PASS: 0 check(s) failed" --script res://tests/test_walk.gd

step "water in the frame at at_ford"
check_script "" --script res://tests/test_water.gd

step "exposure: known colours under the sheet's rig, not clipped, hue kept"
check_script "PASS: 0 check(s) failed" --script res://tests/test_exposure.gd

check_sheet() {
  log="$OUT/$1.log"
  shift
  "$ROOT/sheet.sh" "$@" >"$log" 2>&1
  status=$?
  if [ "$status" -ne 0 ] || grep -Eq '^(ERROR:|SCRIPT ERROR:)' "$log"; then
    echo "FAIL sheet exit $status (see $log)"
    tail -20 "$log"
    fail=1
  fi
}

step "sheet: before and after"
check_sheet pair --before "$HERE/fixture_build" --after "$HERE/fixture_build+downstream" --out "$OUT/pair" \
  --option water=tag:water_level --option paths=kind:lane
quiet "$PYTHON" "$HERE/check_sheet.py" "$OUT/pair" 5 --before "$HERE/fixture_build" --after "$HERE/fixture_build+downstream" || fail=1
"$PYTHON" - "$OUT/pair/diagnostics.json" <<'EOF' || fail=1
import json, sys
d = json.load(open(sys.argv[1]))
codes = [(r["code"], r["subject"], r["data"].get("build")) for r in d["diagnostics"]]
want = ("load.bad_target", "feature.broken.toward", "after")
ok = want in codes and d["status"] == 0
print(("ok   " if ok else "FAIL ") + "sheet diagnostics: the after build's bad bookmark is load.bad_target", codes)
sys.exit(0 if ok else 1)
EOF
"$PYTHON" - "$OUT/pair/sheet.json" <<'EOF' || fail=1
import json, sys
marks = {b["name"]: b for b in json.load(open(sys.argv[1]))["bookmarks"]}
e = marks["at_ford"]["eye"]
d = marks["downstream_view"]["eye"]
t = marks["at_ford"]["target"]
dt = marks["downstream_view"]["target"]
ok = (e["before"] != e["after"] and d["before"] is None and d["after"] is not None
      and t["before"]["at"] != t["after"]["at"] and dt["before"] is None and dt["after"] is not None)
print(("ok   " if ok else "FAIL ") + "sheet.json: at_ford's eye and target moved, each given per build; a bookmark in one build has one", e, t, d, dt)
sys.exit(0 if ok else 1)
EOF

step "sheet: pages of two bookmarks (5 bookmarks, 3 pages)"
check_sheet paged --before "$HERE/fixture_build" --after "$HERE/fixture_build+downstream" --out "$OUT/paged" \
  --option water=tag:water_level --option paths=kind:lane --page 2
quiet "$PYTHON" "$HERE/check_sheet.py" "$OUT/paged" 5 --page 2 --before "$HERE/fixture_build" --after "$HERE/fixture_build+downstream" || fail=1

step "sheet: one build, rewritten in place"
check_sheet one --before "$HERE/fixture_build" --out "$OUT/one"
check_sheet one-again --before "$HERE/fixture_build" --out "$OUT/one"
quiet "$PYTHON" "$HERE/check_sheet.py" "$OUT/one" 4 --one --before "$HERE/fixture_build" || fail=1

step "sheet: bad arguments exit 2 and write nothing"
mkdir -p "$OUT/foreign" && echo x > "$OUT/foreign/keep.txt"
bad_sheet() {
  "$ROOT/sheet.sh" "$@" >"$OUT/rejected.log" 2>&1
  s=$?
  if [ "$s" -ne 2 ] || [ -e "$OUT/bad" ] || [ ! -f "$OUT/foreign/keep.txt" ] ||
      grep -q '^SCRIPT ERROR:' "$OUT/rejected.log"; then
    echo "FAIL exit $s for $*"
    tail -20 "$OUT/rejected.log"
    fail=1
  fi
}
bad_sheet --before "$HERE/fixture_build" --out "$OUT/foreign"
for option in colour=red features=yes diagnostics=x; do
  bad_sheet --before "$HERE/fixture_build" --out "$OUT/bad" --option "$option"
done
bad_sheet --before "$HERE/fixture_build" --out "$OUT/bad" --stream 0
bad_sheet --before "$HERE/fixture_build" --out "$OUT/bad" --frames x
bad_sheet --before "$HERE/fixture_build" --out "$OUT/bad" --page 0
bad_sheet --before "$HERE/fixture_build" --out "$OUT/bad" --far-mask
bad_sheet --out "$OUT/bad"

step "painted material: actual image and repeat reach the shader, warm rebuild reloads changed pixels"
check_script "PASS: built material albedo and warm reload" --script res://tests/test_material_albedo.gd -- "$via" "$OUT/material_albedo"

step "sheet: the player map as before/map.png and the corner map on each walk's eye view"
# fixture_build with fixture_map's export (station's map) beside it, named in its manifest's exports
"$PYTHON" - "$HERE/fixture_build" "$HERE/fixture_map" "$OUT/map_build" <<'EOF' || fail=1
import json, os, shutil, sys
from pathlib import Path
src, mp, dst = map(Path, sys.argv[1:])
shutil.copytree(src, dst)
shutil.copytree(mp / "export", dst / "export")
m = json.loads((dst / "manifest.json").read_text())
m["exports"] = json.loads((mp / "manifest.json").read_text())["exports"]
m["locations"]["pack_root"] = os.path.relpath((src / m["locations"]["pack_root"]).resolve(), dst.resolve())
(dst / "manifest.json").write_text(json.dumps(m, sort_keys=True, separators=(",", ":")) + "\n")
EOF
check_sheet map --before "$OUT/map_build" --out "$OUT/map"
quiet "$PYTHON" "$HERE/check_sheet.py" "$OUT/map" 4 --one --map || fail=1

step "sheet: the surface each bookmark stands on"
check_sheet floor --before "$OUT/floor_build" --out "$OUT/floor"
quiet "$PYTHON" "$HERE/check_sheet.py" "$OUT/floor" 2 --one --before "$OUT/floor_build" || fail=1
"$PYTHON" - "$OUT/floor/sheet.json" <<'EOF' || fail=1
import json, sys
walks = {w["name"]: w["before"] for w in json.load(open(sys.argv[1]))["walks"]}
on = {n: w["on"] for n, w in walks.items()}
ok = on == {"below_floor": {"from": None, "stop": None}, "on_floor": {"from": "hall.floor", "stop": "hall.floor"}}
print(("ok   " if ok else "FAIL ") + "sheet.json: on_floor stands on hall.floor, below_floor on nothing (the cut)", on)
sys.exit(0 if ok else 1)
EOF

[ $fail -eq 0 ] && echo "PASS: Godot loader suite" || echo "FAIL: Godot loader suite"
exit $fail
