#!/usr/bin/env bash
# Run from the repository root with a fresh scratch directory outside the checkout.
set -euo pipefail
scratch=$(cd "${1:?pass an empty scratch directory}" && pwd)
mkdir "$scratch/dist" "$scratch/tests" "$scratch/src"
cmp LICENSE sdk/python/LICENSE

# Isolate the package from the parent repository. Hatchling otherwise
# copies the root .gitignore into the sdist even with an explicit include list.
git -C sdk/python ls-files -z | tar -C sdk/python -cf - --null -T - | tar -C "$scratch/src" -xf -

# With no format flag, uv builds the wheel from the sdist.
uv build --python 3.12 --out-dir "$scratch/dist" "$scratch/src"
export UV_PROJECT_ENVIRONMENT="$scratch/venv"
uv sync --project sdk/python --python 3.12 --locked --no-install-project
py="$UV_PROJECT_ENVIRONMENT/bin/python"
uv pip install --python "$py" --no-deps "$scratch"/dist/*.whl
uv pip check --python "$py"

# The tests put their parent on PYTHONPATH. Copy only the tests so workers
# and the test process both have to import the installed wheel.
cp sdk/python/tests/test*.py "$scratch/tests/"
cd "$scratch"
"$py" -I -m unittest discover -s tests
"$py" -I - <<'PY'
from importlib.metadata import version
from pathlib import Path
import sys
import via
import viasdk

v = version("libvia")
for module in via, viasdk:
    assert Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
assert v == via.__version__ == viasdk.__version__ and via.PROTOCOL == f"via-step-{v.split('.')[0]}"
files = {p.name for p in Path("dist").iterdir() if not p.name.startswith(".")}
assert files == {f"libvia-{v}.tar.gz", f"libvia-{v}-py3-none-any.whl"}, files
print(f"Verified libvia {v} ({via.PROTOCOL})")
PY
