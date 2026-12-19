#!/bin/sh
# Builds via's compiler for the browser, from this checkout, unchanged.
#   sh compiler/build.sh           writes public/play/via.wasm
# The file is committed, so the host that builds the site needs no Rust. Run this and commit the
# result when the engine's crates have changed and the page should run the newer compiler.
# Needs the Rust target once:      rustup target add wasm32-wasip1
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$HERE/../public/play"
cd "$HERE"
# The file is committed and public: no folder of the machine that built it goes into it, and
# two machines write the same names.
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
CARGO=${CARGO_HOME:-$HOME/.cargo}
RUSTUP=${RUSTUP_HOME:-$HOME/.rustup}
export RUSTFLAGS="--remap-path-prefix=$REPO=/via --remap-path-prefix=$CARGO=/cargo --remap-path-prefix=$RUSTUP=/rustup"
cargo build --release --locked --lib --target wasm32-wasip1
cp target/wasm32-wasip1/release/via_play.wasm ../public/play/via.wasm
chmod 644 ../public/play/via.wasm
# Which engine source this is, so the site build can say when the file is behind.
node source.mjs > built-from
node ../scripts/play-files.mjs
