"""A verified group stays together even when the selected source changes (§5)."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if not __package__:
    __package__ = "lib.appearance"

from . import delivery as d


class Selection(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.files = {"tag": b"brass", "figures/label": b"33"}

    def select(self, **changes):
        options = dict(source="one", files=self.files, verify=lambda folder: True)
        return d.select(self.root, **dict(options, **changes))

    def test_one_read_uses_one_directory(self):
        self.assertIsNone(d.selected(self.root))
        first = self.select()
        second = self.select(source="two", files={**self.files, "figures/label": b"95"})
        self.assertEqual(d.selected(self.root), second)
        self.assertEqual((first.path / "figures/label").read_bytes(), b"33")
        self.assertEqual((second.path / "figures/label").read_bytes(), b"95")

    def test_structural_check_cannot_substitute_a_changed_file(self):
        first = self.select()

        def changed(folder):
            (folder / "tag").write_bytes(b"wrong")
            return True

        for verify in (changed, lambda folder: False, lambda folder: None):
            with self.assertRaises(d.Held):
                self.select(source="two", verify=verify)
            self.assertEqual(first, d.selected(self.root))
        (first.path / "tag").unlink()
        with self.assertRaises(d.Held):
            d.selected(self.root)

    def test_reuse_checks_every_file_before_selection(self):
        first = self.select()
        other = self.root / "candidate"
        other.mkdir()
        (other / "tag").write_bytes(b"brass")
        for state in ("missing", "wrong", "extra", "correct"):
            path = other / "figures/label"
            path.parent.mkdir(exist_ok=True)
            if state == "wrong":
                path.write_bytes(b"95")
            if state == "extra":
                path.write_bytes(b"33")
                (other / "extra").write_bytes(b"unreviewed")
            if state == "correct":
                (other / "extra").unlink()
                result = self.select(candidate=other)
                self.assertEqual(result.source, first.source)
                self.assertNotEqual(result.path, other)
                break
            with self.subTest(state=state), self.assertRaises(d.Held):
                self.select(candidate=other)
            self.assertEqual(first, d.selected(self.root))

    def test_only_plain_member_paths(self):
        for bad in ("", "..", "/wrong", "../wrong", "a/../b", "C:/wrong", "a\\b", "a//b", "./b"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.select(files={bad: b"data"})
        for values in ({}, {"text": "data"}, {"one": b"1", "ONE": b"2"}):
            with self.assertRaises(ValueError):
                self.select(files=values)
        self.assertIsNone(d.selected(self.root))

    def test_link_cannot_borrow_a_binding(self):
        first = self.select()
        candidate = self.root / "link"
        candidate.mkdir()
        try:
            (candidate / "tag").symlink_to(first.path / "tag")
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            # A Windows account without link creation privileges can still
            # exercise the rejection once the filesystem reports a link.
            (candidate / "tag").write_bytes(b"brass")
            self.enterContext(patch.object(Path, "is_symlink", lambda path: path == candidate / "tag"))
        with self.assertRaises(d.Held):
            self.select(files={"tag": b"brass"}, candidate=candidate)
        self.assertEqual(first, d.selected(self.root))

    def test_replaced_file_before_switch_cannot_unseat_previous(self):
        first = self.select()

        def change(phase, path):
            if phase == "verified_before_selection":
                (path / "figures/label").write_bytes(b"other")

        with patch.object(d, "_checkpoint", change), self.assertRaises(d.Held):
            self.select(source="two")
        self.assertEqual(d.selected(self.root), first)
