"""Capture guard regressions using disposable files and no display."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from examples.demo import capture
from examples.showreel import showreel


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "result with spaces"
        self.path.mkdir()

    def test_reused_output_refused(self):
        frame = self.path / "f_000.png"
        frame.write_bytes(b"previous footage")
        with self.assertRaisesRegex(SystemExit, "empty"):
            capture.fresh_output(self.path)
        self.assertEqual(frame.read_bytes(), b"previous footage")

    def test_build_uses_selected_executable_and_does_not_grant_trust(self):
        with patch.dict("os.environ", VIA="custom via"), patch.object(capture, "run") as run:
            capture.build(self.path, "demo", "edited", ["edits/north.toml"])
        command = run.call_args_list[0].args[0]
        self.assertEqual(command[:2], ["custom via", "build"])
        self.assertEqual(command[command.index("--change") + 1], "edits/north.toml")
        self.assertEqual(run.call_args_list[1].args[0][:2], ["custom via", "check"])

    def test_draw_checks_frame_numbers_even_when_process_succeeds(self):
        out = self.path / "f_%03d.png"
        with patch.dict("os.environ", GODOT="custom godot"), patch.object(capture, "run") as run:
            run.side_effect = lambda *args: (self.path / "f_000.png").write_bytes(b"png")
            with self.assertRaisesRegex(SystemExit, "f_001"):
                capture.draw(self.path, out, self.path / "frame.log",
                             size=(16, 16), fov=45, sun=(0, 0), orbit=(1, 1, 1, 1, 1, 0, 1, 2))
        self.assertEqual(run.call_args.args[0][0], "custom godot")

    def test_script_error_aborts_even_with_zero_exit(self):
        with patch.object(subprocess, "run") as invoke:
            def broken(*args, **kwargs):
                kwargs["stdout"].write("SCRIPT ERROR: broken fixture\n")
                return subprocess.CompletedProcess(args, 0)
            invoke.side_effect = broken
            with self.assertRaisesRegex(SystemExit, "frame.log"):
                capture.run(["godot"], self.path / "frame.log")

    def test_failed_shot_never_reaches_editor(self):
        with patch.object(showreel, "build_of", return_value=self.path), \
                patch.object(showreel, "render", side_effect=SystemExit("render failed")), \
                patch.object(showreel, "cut") as edit:
            with self.assertRaisesRegex(SystemExit, "render failed"):
                showreel.main(["reel", str(self.path)])
            edit.assert_not_called()

    def test_dissolve_uses_each_source_frame_once(self):
        result = list(showreel.dissolve([range(10), range(10, 20)], lambda a, b, mix: (a, b)))
        self.assertEqual(result, list(range(5)) + list(zip(range(5, 10), range(10, 15))) + list(range(15, 20)))

    def test_supplied_sequence_must_match_the_composed_take(self):
        folder = self.path / "lettered"
        folder.mkdir()
        take = {"per": 10, "states": [{}] * 10}
        (self.path / "timelapse.json").write_text(json.dumps(take))
        for i in range(100):
            (folder / f"{i:03d}.png").write_bytes(b"new")
        with self.assertRaisesRegex(SystemExit, "compose"):
            showreel.demo_frames(self.path)
        capture.seal_timelapse(self.path, 100)
        self.assertEqual(len(showreel.demo_frames(self.path)), 80)
        (folder / "026.png").write_bytes(b"old")
        with self.assertRaisesRegex(SystemExit, "changed"):
            showreel.demo_frames(self.path)
        (folder / "027.png").unlink()
        with self.assertRaisesRegex(SystemExit, "027.png"):
            showreel.demo_frames(self.path)
