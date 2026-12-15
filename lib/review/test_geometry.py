"""World-space observations at the bridge in Alder Crossing, all in mm."""

from itertools import combinations
import unittest

if not __package__:
    __package__ = "lib.review"

from .geometry import Envelope, Part, Support, clearance


def rectangle(a, b, c, d):
    return ((a, b, c), (c, d, a))


def flat(x0, x1, y0, y1, z):
    return rectangle((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))


ROUTE = ((54000, 28000, 3500), (74000, 28000, 3500))
BODY = Envelope(350, 1800, 1200, 0)
DECK = Support("bridge.deck", flat(54000, 74000, 25500, 30500, 3500))
ARM = flat(63800, 64200, 27750, 30000, 4800)


class Walk(unittest.TestCase):
    def test_bracket_after_binding_and_repair(self):
        # The top and underside of a box enter at the same station.
        box = flat(63800, 64200, 27750, 30000, 5100) + ARM
        self.assertEqual(clearance(ROUTE, BODY, [Part("box", box)], [DECK]).deficit_mm, 500)
        for route, x in ((ROUTE, 63800), (ROUTE[::-1], 64200)):
            for collision in (ARM, ()):
                part = Part("bracket", ARM, collision)
                hit = clearance(route, BODY, [part], [DECK])
                self.assertEqual((hit.part, hit.reason, hit.at_mm, hit.distance_mm, hit.deficit_mm),
                                 ("bracket", "headroom", (x, 28000, 3500), 9800, 500))
                self.assertEqual(hit.source, "collider" if collision else "visual")
            clear = Part("bracket", flat(63800, 64200, 29250, 30000, 4800))
            self.assertIsNone(clearance(route, BODY, [clear], [DECK]))

    def test_body_width_touch_and_nearest(self):
        thin = flat(64000, 64001, 27000, 29000, 3600)
        left = Part("rail", (), flat(65000, 66000, 28250, 29000, 4150))
        parts = [left, Part("z", thin), Part("a", thin)]
        for order in (parts, parts[::-1]):
            hit = clearance(ROUTE, BODY, order, [DECK])
            self.assertEqual((hit.reason, hit.part), ("body", "a"))
        hit = clearance(ROUTE[::-1], BODY, parts, [DECK])
        self.assertEqual((hit.reason, hit.part, hit.deficit_mm), ("width", "rail", 100))
        self.assertIsNone(clearance(ROUTE, BODY, [
            Part("wall", flat(55000, 57000, 28350, 29000, 4300)),
            Part("ceiling", flat(55000, 57000, 27000, 29000, 5300))], [DECK]))

    def test_support_intervals_slope_turn_and_thin_gap(self):
        route = ((0, 0, 0), (3000, 4000, 500), (3000, 6000, 500))
        slope = Support("ramp", rectangle((-400, 300, 0), (400, -300, 0),
                                           (3400, 3700, 500), (2600, 4300, 500)))
        landing = Support("landing", flat(2000, 4000, 4000, 6000, 500))
        self.assertIsNone(clearance(route, BODY, [], [landing, slope]))
        landing = Support("landing", flat(2000, 4000, 4001, 6000, 500))
        gap = clearance(route, BODY, [], [slope, landing])
        self.assertEqual((gap.reason, gap.distance_mm, gap.deficit_mm), ("support", 5000, 1))
        self.assertEqual(clearance(ROUTE, BODY, [], []).deficit_mm, 20000)

    def test_first_gap_survives_subdivision_until_actual_contact(self):
        stock = flat(0, 350, -60, 60, 0) + flat(850, 1200, -60, 60, 0)
        tip = ((600, 0, 0), (590, 10, 0), (610, 10, 0))
        cuts = (250, 350, 400, 600, 850, 910)
        for faces, expected in ((stock, 500), (stock + (tip,), 250)):
            errors = []
            for n in range(len(cuts) + 1):
                for mid in combinations(cuts, n):
                    route = [(x, 0, 0) for x in (0, *mid, 1200)]
                    for path, start in ((route, 350), (route[::-1], 850)):
                        hit = clearance(path, BODY, [], [Support("bed", faces)])
                        if (hit.at_mm, hit.distance_mm, hit.deficit_mm) != ((start, 0, 0), 350, expected):
                            errors.append((path, hit))
            self.assertEqual(len(errors), 0, (expected, errors[:1]))

    def test_gap_across_bend_rounded_once_and_obstruction_precedence(self):
        route = ((0, 0, 0), (1, 1, 1), (0, 2, 2))
        self.assertEqual(clearance(route, BODY, [], []).deficit_mm, 3)
        route = ((0, 0, 0), (400, 0, 0), (400, 300, 0), (900, 300, 0))
        stock = flat(0, 350, -10, 10, 0) + flat(550, 900, 290, 310, 0)
        bed = [Support("bed", stock)]
        gap = clearance(route, BODY, [], bed)
        self.assertEqual((gap.at_mm, gap.distance_mm, gap.deficit_mm), ((350, 0, 0), 350, 500))
        bar = Part("bar", flat(350, 360, -10, 10, 100))
        self.assertEqual(clearance(route, BODY, [bar], bed).part, "bar")

    def test_invalid_inputs_name_the_problem(self):
        for route in (ROUTE[:1], (ROUTE[0], ROUTE[0]), ((0, 0, 0), (1.2, 1, 0))):
            with self.assertRaisesRegex(ValueError, "route"):
                clearance(route, BODY, [], [])
        with self.assertRaisesRegex(ValueError, "bracket"):
            clearance(ROUTE, BODY, [Part("bracket", ARM)] * 2, [DECK])
        with self.assertRaisesRegex(ValueError, "arm"):
            clearance(ROUTE, BODY, [Part("arm", ((ROUTE[0],) * 3,))], [DECK])


class Reservations(unittest.TestCase):
    def test_deck_only_and_rotated_entry(self):
        from .geometry import Reservation, conflicts

        zone = Reservation("landing", "deck", (0, 0, 3000), (3000, 4000, 3000),
                           500, 0, 2000, ("solid",))
        floor = Support("deck", flat(-1000, 5000, -1000, 5000, 3000))
        crate = flat(1400, 1600, 1900, 2100, 3200)
        below = Part("lower", flat(1400, 1600, 1900, 2100, 200))
        allowed = Part("light", crate, category="lamp")
        outside = Part("off-axis", flat(200, 400, 3100, 3300, 3200))
        touch = Part("top", flat(1400, 1600, 1900, 2100, 5000))
        parts = [outside, allowed, below, touch]
        self.assertEqual(conflicts(zone, parts, [floor], (3, 4)), ())
        for entry in ((-3, -4), (-4, 3)):
            self.assertEqual(conflicts(zone, [], [floor], entry)[0].reason, "entry")
        wrong = Support("other", floor.triangles)
        self.assertEqual(conflicts(zone, [], [wrong], (3, 4))[0].reason, "support")
        parts += [Part("b", crate), Part("a", (), crate)]
        hits = conflicts(zone, parts, [floor], (3, 4))
        self.assertEqual([(h.reservation, h.part) for h in hits], [("landing", "a"), ("landing", "b")])
        self.assertEqual(hits, conflicts(zone, reversed(parts), [floor], (3, 4)))


class Sightlines(unittest.TestCase):
    def test_arch_insert_and_removable_roof(self):
        from fractions import Fraction
        from .geometry import sightlines

        def panel(x, low, high):
            return rectangle((x, -1000, low), (x, 1000, low), (x, 1000, high), (x, -1000, high))

        eye = (0, 0, 1600)
        targets = ((10000, 0, 1600), (10000, 0, 4000))
        arch = Part("lintel", panel(5000, 2500, 3000))
        insert = Part("insert", panel(5000, 0, 2500))
        ridge = Part("ridge", panel(3000, 0, 1800))
        roof = Part("roof", flat(1000, 4000, -1000, 1000, 2200))
        opened = sightlines(eye, targets, [arch])
        self.assertEqual((opened.visible, opened.occluders), (Fraction(1, 2), (None, "lintel")))
        self.assertEqual(sightlines(eye, targets, [arch, insert]).visible, 0)
        blocked = [arch, ridge, insert, roof]
        self.assertEqual(sightlines(eye, targets, blocked).occluders, ("ridge", "roof"))
        self.assertEqual(sightlines(eye, targets, reversed(blocked)).occluders, ("ridge", "roof"))
        self.assertEqual(sightlines(eye, targets, [ridge, arch]).occluders, ("ridge", "lintel"))
        self.assertEqual(sightlines(eye, targets, []).visible, 1)

    def test_ties_endpoints_and_explicit_opacity(self):
        from .geometry import sightlines

        p, q = (64000, 28000, 4000), (64000, 28000, 6000)
        parts = [Part("a", ARM, category="transparent"), Part("leaf", ARM, category="foliage"),
                 Part("collider", (), ARM)]
        self.assertEqual(sightlines(p, [q], parts).visible, 1)
        self.assertEqual(sightlines(p, [q], parts, ignored=()).occluders, ("a",))
        self.assertEqual(sightlines(p, [(64000, 28000, 4800)], [Part("arm", ARM)]).visible, 1)
        with self.assertRaisesRegex(ValueError, "sample"):
            sightlines(p, [], [])
