"""U8 (conformance.md 5): what a build holds that spec/usd.md has no row for.

The chapter says what becomes of every file of a build and every key of its JSON files in the
OpenUSD form. Whoever adds one to the build format adds its row, or this check fails.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

from . import canon

TABLE = re.compile(r"^\| ([^|\n]+) \|[^\n]*\n\|(?:---\|)+\n((?:\|[^\n]*\n)+)", re.M)


@lru_cache(maxsize=4)
def read(chapter: Path) -> tuple[dict[str, dict], re.Pattern[str]]:
    """The rows of `chapter`: for each JSON file the tree of keys it lists, and the files as one
    pattern. A name in angle brackets stands for any; a row covers all that is under its key."""
    keys: dict[str, dict] = {"manifest.json": {}}
    files: list[str] = []
    for head, body in TABLE.findall(chapter.read_text(encoding="utf-8")):
        names = [n for row in body.splitlines() for n in re.findall("`([^`]+)`", row.split(" | ")[0])]
        if head.startswith("Key of `"):
            tree = keys.setdefault(head.split("`")[1], {})
        elif head == "Left out":
            tree = keys["manifest.json"]
            files += names
        elif head == "File of the build":
            files += names
            continue
        else:
            continue
        for name in names:
            branch = tree
            for step in name.replace("[]", ".[]").split("."):
                branch = branch.setdefault("<>" if step.startswith("<") else step, {})
    if not files:
        raise ValueError(f"{chapter}: no table of files")
    one = "|".join(re.sub(r"<\w+>$", ".+", re.sub(r"<\w+>/", "[^/]+/", re.sub(r"([.])", r"\\\1", f))) for f in files)
    return keys, re.compile(one)


def _keys(value: Any, tree: dict, path: str) -> Iterator[str]:
    if not tree:
        return
    if isinstance(value, dict):
        for key, inner in value.items():
            here = f"{path}.{key}" if path else key
            branch = tree.get(key, tree.get("<>"))
            if branch is None:
                yield here
            else:
                yield from _keys(inner, branch, here)
    elif isinstance(value, list):
        for inner in value:
            yield from _keys(inner, tree["[]"], path + "[]") if "[]" in tree else [path + "[]"]


def missing(chapter: Path, build: Path) -> list[str]:
    """Each key and file of `build` without a row, once."""
    trees, files = read(chapter)
    held = sorted(p.relative_to(build).as_posix() for p in build.rglob("*") if p.is_file())
    found = [f"the file {name}" for name in held if not files.fullmatch(name)]
    for name, tree in sorted(trees.items()):
        path = build / name
        if path.is_file():
            found += dict.fromkeys(f"`{key}` in {name}" for key in _keys(canon.loads(path.read_bytes()), tree, ""))
    return found
