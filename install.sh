#!/bin/sh
# Bootstrap the source installer with an isolated standard-library interpreter.
set -eu
installer=$(dirname "$0")/tools/install/installer.py
for python in python3 python3.14 python3.13 python3.12 python3.11; do
    if command -v "$python" >/dev/null 2>&1 &&
       "$python" -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
        exec "$python" -IB "$installer" "$@"
    fi
done
if command -v uv >/dev/null 2>&1; then
    exec uv run --no-project --python 3.12 -- python -IB "$installer" "$@"
fi
echo "install.sh requires Python 3.11 or later, or uv" >&2
exit 1
