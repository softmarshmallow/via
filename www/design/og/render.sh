#!/bin/sh
# Draws public/og.png from design/og/og.html, at twice the size and then halved, so the type is clean.
#   sh design/og/render.sh [dark]       needs Google Chrome, and sips (macOS)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OG_OUT:-$HERE/../../public/og.png}
CHROME=${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}
TMP=$(mktemp -d)
node "$HERE/contours.mjs" 2>/dev/null | head -1
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
  --window-size=1200,630 --virtual-time-budget=8000 --user-data-dir="$TMP/profile" \
  --screenshot="$TMP/og@2x.png" --allow-file-access-from-files "file://$HERE/og.html" >/dev/null 2>&1
sips -z 630 1200 "$TMP/og@2x.png" --out "$OUT" >/dev/null
echo "og.png $(wc -c < "$OUT" | tr -d ' ') bytes"
rm -rf "$TMP"
