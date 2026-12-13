"""Deliberately read a clock outside the step key to exercise build.md case 50."""

from pathlib import Path


def export(step):
    tick = int(Path("clock.txt").read_text(encoding="ascii"))
    (Path(step.out.folder) / "stamp.json").write_bytes(b'{"tick":%d}\n' % tick)
