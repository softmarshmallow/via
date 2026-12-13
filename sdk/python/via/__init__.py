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
