#!/bin/sh
# Builds via's compiler for the browser, from this checkout, unchanged.
#   sh compiler/build.sh           writes public/play/via.wasm and public/play/files.json
# Needs the Rust target once:      rustup target add wasm32-wasip1
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$HERE/../public/play"
cd "$HERE"
cargo build --release --locked --lib --target wasm32-wasip1
cp target/wasm32-wasip1/release/via_play.wasm ../public/play/via.wasm
node bundle.mjs "$HERE/../../lib" "$(git -C "$HERE" rev-parse --short HEAD)"
