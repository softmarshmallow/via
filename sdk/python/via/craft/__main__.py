"""Run a trusted Craft drawing in this Python environment."""

import argparse
from pathlib import Path
import runpy
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path, help="Python source to execute")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="arguments for the drawing")
    args = parser.parse_args()
    if not args.drawing.is_file():
        parser.error(f"Missing drawing {args.drawing}. Supply a Python file.")
    drawing = args.drawing.resolve()
    sys.path.insert(0, str(drawing.parent))
    sys.argv = [str(drawing), "--", *args.args]
    runpy.run_path(str(drawing), run_name="__main__")


if __name__ == "__main__":
    main()
