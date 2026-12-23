"""Public API for Via steps. The launcher and API share one implementation."""

from viasdk import (
    PROTOCOL,
    Cancelled,
    FeatureList,
    NotAWorker,
    RpcError,
    Step,
    __all__ as __all__,
    __version__,
    attrs,
    ground,
    kit,
    metres,
    request,
)


def runtime_path():
    """Return the installed wheel's runtime directory for copying examples and loaders."""
    from pathlib import Path

    root = Path(__file__).resolve().parent / "_runtime"
    if not (root / "via-distribution.json").is_file():
        raise FileNotFoundError("runtime_path() requires the installed libvia platform wheel")
    return root


def library(name):
    """Return a wheel authoring module by public ID."""
    from importlib import import_module
    import json

    modules = {"land.contact": "land.contact", "review.geometry": "review.geometry",
               "review.surfaces": "review.surfaces", "masonry.boundary": "masonry.boundary",
               "appearance.measure": "appearance.measure", "appearance.transfer": "appearance.transfer",
               "appearance.painted_wood": "appearance.painted_wood",
               "appearance.recovery": "appearance.recovery", "appearance.delivery": "appearance.delivery",
               "appearance.placement": "appearance.placement"}
    if not isinstance(name, str) or name not in modules:
        raise ValueError(f"Unknown library {name!r}. Choose from {', '.join(modules)}.")
    root = runtime_path()
    marker = json.loads((root / "via-distribution.json").read_bytes())
    if (not isinstance(marker, dict) or marker.get("format") != "via-distribution-1"
            or marker.get("runtime") != "wheel"):
        raise ValueError("Install a via-distribution-1 wheel to load authoring libraries.")
    module = modules[name]
    if not root.joinpath("lib", *module.split(".")).with_suffix(".py").is_file():
        raise FileNotFoundError(f"Missing library {name}. Reinstall the complete libvia wheel.")
    return import_module(f"._runtime.lib.{module}", __name__)


def _wheel_env():
    """Keep the installing interpreter's virtual environment when launching a native program."""
    import os
    import sys

    env = dict(os.environ, VIA_WHEEL_PYTHON=sys.executable)
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    return env
