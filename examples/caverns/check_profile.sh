#!/bin/sh
# Build the same chamber twice and sample visibility and walkability in Godot.
# Pass --render as the second argument for a six-panel graphical comparison.
set -eu

root=$(pwd)
source="$root/examples/caverns"
out="${1:-$root/runs/cavern-profile}"
via="${VIA:-via}"
godot="${GODOT:-godot}"
python="${PYTHON:-python3}"

mkdir -p "$out"
out=$(cd "$out" && pwd)
"$python" "$source/profile_landmark.py" "$out"
{ printf 'pack = "profile-pack.toml"\n'; cat "$source/world.toml"; } > "$out/profile-world.toml"
{ cat "$source/chamber.toml"; printf 'landmark = "standing_stone"\n'; } > "$out/profile-baseline.toml"
{
    cat "$out/profile-baseline.toml"
    printf 'profile_edits = [{ at = 12, radius = 5, ceiling_drop = 4, right_inset = 2 }]\n'
} > "$out/profile-edited.toml"
for variant in baseline edited; do
    "$python" -I "$root/tools/caverns/author.py" "$out/profile-world.toml" \
        "$out/profile-$variant.toml" --out "$out/$variant" --via "$via" --lib "$root/lib"
    "$via" check "$out/$variant"
done
if [ "${2:-}" = "--render" ]; then
    set --
else
    set -- --headless
fi
"$godot" "$@" --path "$root/engines/godot" --log-file "$out/godot.log" \
    --script "$source/check_profile.gd" -- "$out"
