"""Use the installed SDK in a copy, or this checkout's SDK for direct Blender calls."""

import os
import sys
from importlib.util import find_spec
from pathlib import Path


def _select():
    # Blender normally ignores the host interpreter's site-packages.
    selected = os.getenv("VIA_CRAFT_PATH")
    here = Path(__file__).resolve().parent
    source = here.parent.parent / "sdk/python"
    if selected:
        root = Path(selected).resolve()
        if not (root / "via/craft/__init__.py").is_file():
            raise ImportError("VIA_CRAFT_PATH must name the directory containing via/craft.")
        sys.path.append(str(root))
    elif here.parent.name == "examples" and (source / "via/craft/__init__.py").is_file():
        # Keep the installed review libraries available to the host. Blender
        # and older environments can use the checkout for direct drawings.
        package = find_spec("via")
        if not package or not package.origin or not Path(package.origin).with_name("craft").is_dir():
            sys.path.insert(0, str(source))
    try:
        from via import craft
    except ImportError as error:
        raise ImportError(
            "Use a libvia wheel containing Craft. Run python -m via.craft drawing.py output."
        ) from error
    if selected and Path(craft.__file__).resolve() != root / "via/craft/__init__.py":
        raise ImportError("Another Craft installation took precedence. Check VIA_CRAFT_PATH.")
    return craft


craft = _select()
