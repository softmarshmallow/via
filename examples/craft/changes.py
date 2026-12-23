"""Compare two copies using the Craft SDK."""

import argparse
import json
from pathlib import Path

from _sdk import craft

compare = craft.compare
load = craft.load
verify = craft.verify

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--level", choices=("close", "play", "far"), default="close")
    parser.add_argument(
        "--protect", action="append", default=[], metavar="PART", help="require a fixed part"
    )
    args = parser.parse_args()
    try:
        before = load(args.before, args.level)
        after = load(args.after, args.level)
        print(json.dumps(compare(before, after, protected=args.protect), indent=2))
    except ValueError as error:
        parser.error(str(error))
