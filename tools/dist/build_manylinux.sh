#!/usr/bin/env bash
# Build the wheel's three executables on a native Linux runner, from the repository root.
set -euo pipefail

arch=${1:?usage: bash tools/dist/build_manylinux.sh x86_64|aarch64}
case "$arch" in
    x86_64) digest=a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e ;;
    aarch64) digest=daedec8eee37001857cff8e048a301ccb6b70ac8e3c7200b6c431a8748028e96 ;;
    *) echo "Unsupported Linux architecture: $arch" >&2; exit 2 ;;
esac
image="quay.io/pypa/manylinux_2_28_${arch}@sha256:$digest"
host="$arch-unknown-linux-gnu"
if [[ $(uname -m) != "$arch" ]] || ! rustc -vV | grep -Fx "host: $host"; then
    echo "Expected a native $host Rust toolchain and runner" >&2
    exit 1
fi

# Leave sources available to the host's offline license inventory. Only the registry
# and the pinned toolchain enter the container, without rustup proxies or credentials.
cargo fetch --locked --target "$host"
registry="${CARGO_HOME:-$HOME/.cargo}/registry"
sysroot=$(rustc --print sysroot)
mkdir -p target/release
rm -f target/release/.via-manylinux-verified
docker run --rm -i --network none --user "$(id -u):$(id -g)" \
    --mount "type=bind,src=$sysroot,dst=/toolchain,readonly" \
    --mount "type=bind,src=$registry,dst=/registry,readonly" \
    --mount "type=bind,src=$PWD/Cargo.toml,dst=/src/Cargo.toml,readonly" \
    --mount "type=bind,src=$PWD/Cargo.lock,dst=/src/Cargo.lock,readonly" \
    --mount "type=bind,src=$PWD/crates,dst=/src/crates,readonly" \
    --mount "type=bind,src=$PWD/sdk/python/via,dst=/src/sdk/python/via,readonly" \
    --mount "type=bind,src=$PWD/sdk/python/viasdk,dst=/src/sdk/python/viasdk,readonly" \
    --mount "type=bind,src=$PWD/target/release,dst=/out" \
    --workdir /src --entrypoint /bin/bash "$image" -s <<'BUILD'
set -euo pipefail
export PATH="/toolchain/bin:$PATH" HOME=/tmp CARGO_HOME=/tmp/cargo
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_STRIP=debuginfo
# Start with an empty target directory so no Ubuntu-built objects can be reused.
export CARGO_TARGET_DIR=/tmp/target
mkdir "$CARGO_HOME"
cp -R /registry "$CARGO_HOME/registry"
cargo build --locked --offline --release -p via-cli -p via-terrain -p via-craft
install -m 755 /tmp/target/release/{via,via-terrain,via-craft} /out/
BUILD

# Inspect each executable independently, including binaries without a .so suffix.
LC_ALL=C python3 - "$arch" <<'PYTHON'
import re
import subprocess
import sys

arch = sys.argv[1]
machine, loader = {
    "x86_64": ("Advanced Micro Devices X86-64", "ld-linux-x86-64.so.2"),
    "aarch64": ("AArch64", "ld-linux-aarch64.so.1"),
}[arch]
allowed = {loader, "libc.so.6", "libdl.so.2", "libgcc_s.so.1", "libm.so.6",
           "libpthread.so.0", "librt.so.1"}
for program in ("via", "via-terrain", "via-craft"):
    path = f"target/release/{program}"
    elf = subprocess.check_output(["readelf", "-WhdV", path], text=True)
    if not re.search(rf"Machine:\s+{re.escape(machine)}\s*$", elf, re.MULTILINE):
        raise SystemExit(f"{path}: expected {machine}")
    needed = set(re.findall(r"\(NEEDED\).*?\[(.*?)\]", elf))
    if not needed or needed - allowed or re.search(r"\((?:RUNPATH|RPATH)\)", elf):
        raise SystemExit(f"{path}: unexpected dependencies or search path\n{elf}")
    versions = re.findall(r"Name: GLIBC_(\S+)", elf)
    if not versions or any(not re.fullmatch(r"\d+(?:\.\d+)+", v) for v in versions):
        raise SystemExit(f"{path}: unexpected glibc versions {versions}")
    required = max(tuple(map(int, v.split("."))) for v in versions)
    print(path, arch, sorted(needed), "glibc", ".".join(map(str, required)))
    if required > (2, 28):
        raise SystemExit(f"{path}: requires glibc newer than 2.28")
PYTHON

# Bind the packaging check to exactly the executables inspected above.
cd target/release
sha256sum via via-terrain via-craft > .via-manylinux-verified
