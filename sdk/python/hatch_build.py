"""Platform tags for Via's self-contained native wheels."""

import json
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class NativeWheel(BuildHookInterface):
    def initialize(self, version, build_data):
        # Local editable installs are for developing the step API.
        if version == "editable":
            return
        marker = Path(self.root, "via", "_runtime", "via-distribution.json")
        if not marker.is_file():
            raise RuntimeError("Build a platform wheel with tools/dist/build_wheel.py")
        platform = json.loads(marker.read_bytes())["platform"]
        build_data["tag"] = f"py3-none-{platform}"
        build_data["pure_python"] = False
