#!/bin/sh
# Build and test the authored examples and one-edit variants from the repository root.
set -eu

root=$(pwd)
source="$root/examples/caverns"
out="${1:-$root/runs/caverns}"
mkdir -p "$out"
out=$(cd "$out" && pwd)
via="${VIA:-via}"
godot="${GODOT:-godot}"
python="${PYTHON:-python3}"

sed 's/at = \[32, 24\]/at = [60, 24]/' "$source/world.toml" > "$out/moved.toml"
cp "$source/chamber.toml" "$out/wide.toml"
printf 'width = 8\n' >> "$out/wide.toml"
cp "$source/chamber.toml" "$out/skylight.toml"
printf 'skylight_offset = 1.5\n' >> "$out/skylight.toml"
cp "$source/ledges.toml" "$out/no-ramp.toml"
printf 'ramp = false\n' >> "$out/no-ramp.toml"

build() {
    "$python" -I "$root/tools/caverns/author.py" "$2" "$3" --out "$out/$1" --via "$via" --lib "$root/lib"
    "$via" check "$out/$1"
    "$python" "$source/check_surfaces.py" "$via" "$2" "$out/$1" "$1"
    "$godot" --headless --path "$root/engines/godot" --log-file "$out/godot.log" \
        --script "$source/check.gd" -- "$out/$1" "$1"
}

build chamber "$source/world.toml" "$source/chamber.toml"
build moved "$out/moved.toml" "$source/chamber.toml"
build wide "$source/world.toml" "$out/wide.toml"
build skylight "$source/world.toml" "$out/skylight.toml"
build ledges "$source/world.toml" "$source/ledges.toml"
build no-ramp "$source/world.toml" "$out/no-ramp.toml"
