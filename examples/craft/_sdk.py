"""Use the active Python SDK. A direct checkout run can also use sdk/python."""

import sys
from importlib.util import find_spec
from pathlib import Path


def _select():
    here = Path(__file__).resolve().parent
    source = here.parent.parent / "sdk/python"
    if here.parent.name == "examples" and (source / "via/craft/__init__.py").is_file():
        package = find_spec("via")
        if not package or not package.origin or not Path(package.origin).with_name("craft").is_dir():
            sys.path.insert(0, str(source))
    try:
        from via import craft
    except ImportError as error:
        raise ImportError(
            "Use a libvia wheel containing Craft. Run python -m via.craft drawing.py output."
        ) from error
    return craft


craft = _select()
