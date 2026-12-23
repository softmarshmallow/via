"""Open one leaf. Turn its handle in the moving frame. Refit one panel."""

import changes
import compare
from test_gallery import DrawingCase


class Door(DrawingCase):
    def test_leaves(self):
        base = self.draw("door", "base")
        opened = self.draw("door", "swing", "--edit")
        pressed = self.draw("door", "turn", "--edit", "--press")
        a, b, c = map(changes.load, [base, opened, pressed])
        for before, after, moving, mounts in [
            (a, b, "left.", {"left_spindle", "left_grip"}),
            (b, c, "left.handle.", {"left_grip"}),
        ]:
            fixed = [name for name in before["parts"] if not name.startswith(moving)]
            diff = changes.compare(before, after, protected=fixed)
            self.assertEqual(set(diff["mounts"]), mounts)
            self.assertIn("frame.sill", fixed)
            self.assertIn("right.glass", fixed)
            self.assertEqual(set(diff["parts"]), before["parts"].keys() - set(fixed))
            for part in diff["parts"].values():
                self.assertTrue(part.get("rotated"))
                self.assertLessEqual(part.keys(), {"rotated", "moved_mm"})
        self.assertEqual(diff["parts"]["left.handle.lever"], {"rotated": True})
        self.assertEqual(diff["parts"]["left.handle.tip"], {"rotated": True, **diff["mounts"]["left_grip"]})

        for folder, spindle, grip in [
            (base, (92, 31, 1070), (240, 108, 1070)),
            (opened, (461, 725, 1070), (605, 640, 1070)),
            (pressed, (461, 725, 1070), (598, 651, 1010)),
        ]:
            points = compare.measure(folder, "close.glb", ["left_pin", "left_spindle", "left_grip"])
            self.assertEqual(points["left_pin"], (902, 45, 1150))
            self.assertEqual(points["left_spindle"], spindle)
            self.assertEqual(points["left_grip"], grip)

        opposite = changes.load(self.draw("door", "right", "--right"))
        diff = changes.compare(a, opposite)
        self.assertEqual(set(diff["parts"]), {k for k in a["parts"] if k.startswith("right.")})
        self.assertEqual(set(diff["mounts"]), {"right_spindle", "right_grip"})
        panel = changes.load(self.draw("door", "panel", "--swap"))
        self.assertEqual(
            changes.compare(a, panel),
            {
                "parts": {"left.panel": {"reshaped": True, "reshaded": True, "refinished": True}},
                "mounts": {},
            },
        )
        self.draw("door", "off", "--edit", "--misfit", rejection="left.knuckle1 clearance -1.18 mm")
        self.unchanged(base, self.draw("door", "restore"))

    def test_stand_in_swing(self):
        base = self.draw("door", "closed")
        for side, x, swing, other in [
            ("left", "-300", "--edit", "--right"),
            ("right", "300", "--right", "--edit"),
        ]:
            parked = self.draw("door", side, "--stand", x)
            opened = self.draw("door", side + "-other", "--stand", x, other)
            keep = [k for k in changes.load(parked)["parts"] if k.startswith(("stand.", side + "."))]
            self.assertIn("stand.post", keep)
            changes.compare(changes.load(parked), changes.load(opened), protected=keep)
            self.draw(
                "door",
                side + "-hit",
                "--stand",
                x,
                swing,
                rejection=f"{side} swing at 16 deg. {side}.handle.inset crosses stand.board. Endpoints clear.",
            )
        self.draw("door", "clear", "--edit", "--right", "--press", "--swap", "--stand", "-1200")
        self.unchanged(base, self.draw("door", "restored"))
