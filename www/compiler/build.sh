#!/bin/sh
# Builds via's compiler for the browser, from a commit of this repository (default HEAD).
# The repository is only read (`git archive`); everything is written under compiler/.work.
#   sh compiler/build.sh           writes public/play/via.wasm and public/play/files.json
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
VIA=${VIA_REPO:-"$HERE/../.."}
COMMIT=${VIA_COMMIT:-HEAD}
W="$HERE/.work"; SRC="$W/src"
rm -rf "$SRC"; mkdir -p "$SRC" "$HERE/../public/play"
git -C "$VIA" archive "$COMMIT" Cargo.toml Cargo.lock rust-toolchain.toml clippy.toml crates lib | tar -x -C "$SRC"
cp -R "$HERE/crates/vfs" "$HERE/crates/via-web" "$SRC/crates/"
cd "$SRC"
perl -0pi -e 's/members = \[/members = [\n    "crates\/vfs", "crates\/via-web",/' Cargo.toml
# The one change to the compiler's own code: files are read through `vfs`, which in a browser is memory.
for c in via-doc via-model; do
  grep -rlE 'std::fs|\.is_file\(\)|\.is_dir\(\)' "crates/$c/src" | while read -r f; do
    perl -pi -e 's/std::fs::/vfs::/g; s/use std::fs;/use vfs as fs;/; s/\.is_file\(\)/.v_is_file()/g; s/\.is_dir\(\)/.v_is_dir()/g' "$f"
    perl -0pi -e 's/\A((?:\s*\/\/!.*\n|\s*\n|#!\[[^\]]*\]\s*\n)*)/$1#[allow(unused_imports)] use vfs::PathX as _;\n/' "$f"
  done
  perl -0pi -e 's/\[dependencies\]\n/[dependencies]\nvfs = { path = "..\/vfs" }\n/' "crates/$c/Cargo.toml"
done
export CARGO_TARGET_DIR="$W/target" CARGO_PROFILE_RELEASE_DEBUG=false CARGO_PROFILE_RELEASE_STRIP=true
cargo build --release -p via-web --lib --target wasm32-unknown-unknown
cp "$W/target/wasm32-unknown-unknown/release/via_web.wasm" "$HERE/../public/play/via.wasm"
node "$HERE/bundle.mjs" "$SRC/lib" "$COMMIT"
