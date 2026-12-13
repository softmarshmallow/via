#!/bin/sh
# Run at the root of the Via checkout with Godot 4.7 and FFmpeg with libx264.
set -eu
out=${1:?Supply a new frame directory}
mkdir "$out"
out=$(cd "$out" && pwd)
python3 examples/vegetation/moss_wall_native/run.py --rendering-method forward_plus \
    --audio-driver Dummy --disable-vsync res://meadow/take.tscn -- --capture="$out"
test -s "$out/191.png"
ffmpeg -v error -framerate 48 -i "$out/%03d.png" -an \
    -vf "tmix=frames=2,select='mod(n,2)',setpts=N/(24*TB),scale=1280:720:flags=lanczos:out_color_matrix=bt709" \
    -frames:v 96 -r 24 -c:v libx264 -crf 13 -preset slow -threads 4 -pix_fmt yuv420p \
    -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart "$out/meadow.mp4"
