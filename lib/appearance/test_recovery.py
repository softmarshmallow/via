"""Compare the separate hatch workflow with and without the §5 review."""

from dataclasses import replace
import unittest

if not __package__:
    __package__ = "lib.appearance"

from . import recovery as r


class Hatch(unittest.TestCase):
    def setUp(self):
        self.grant = r.Omission("B", "former_seat", "missing", "distant")
        self.request = dict(source="B", part="hatch", relationship="former_seat", matches=0,
                            permission=self.grant, outputs=("near", "distant", "pack", "badge"),
                            affected=("near", "distant"), depends={"pack": ("near", "distant")},
                            verify=lambda output: True)

    def test_hatch_without_review(self):
        # Reconstruct the V3 hatch author's checks without calling review.
        for stock, matches, grant, valid in (
                ("B", 0, None, True), ("B", 0, self.grant, True), ("C", 0, self.grant, True),
                ("B", 2, self.grant, True), ("B", 1, None, True), ("B", 0, self.grant, False)):
            with self.subTest(stock=stock, matches=matches, grant=grant, valid=valid):
                current = []
                near = matches == 1
                distant = near or (stock == "B" and matches == 0 and grant == self.grant)
                if near:
                    current.append("near")
                if distant and valid:
                    current.append("distant")
                if near and distant and valid:
                    current.append("pack")
                current.append("badge")
                result = r.review(**dict(self.request, source=stock, matches=matches, permission=grant,
                                         verify=lambda name: name != "distant" or valid))
                self.assertEqual(list(result.current), current)

    def test_omission_cannot_release_compound_output(self):
        result = r.review(**dict(self.request, permission=replace(self.grant, output="pack")))
        self.assertEqual(result.current, ("badge",))
        self.assertEqual(result.status["pack"], "dependency")
        self.assertEqual(result.omissions, ())

    def test_bad_requests_cannot_start_exports(self):
        for change in (dict(matches=-1), dict(matches=True), dict(matches=1, removed=True),
                       dict(affected=("typo",)), dict(affected=()), dict(source=""),
                       dict(depends={"pack": ("unknown",)}), dict(depends={"near": ("pack",)}),
                       dict(outputs=("near", "distant", "pack", "pack"))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                r.review(**dict(self.request, verify=self.fail, **change))
        with self.assertRaises(ValueError):
            replace(self.grant, action="any")

    def test_failed_close_holds_dependants_even_for_resolved_edit(self):
        checked = []

        def verify(name):
            checked.append(name)
            return name != "near"

        result = r.review(**dict(self.request, matches=1, verify=verify))
        self.assertEqual(result.held, ("near", "pack"))
        self.assertEqual(checked, ["near", "distant", "badge"])
        self.assertEqual(result.job, "incomplete")
        self.assertEqual(result.omissions, ())

    def test_single_distant_request(self):
        result = r.review(**dict(self.request, outputs=("distant",), affected=("distant",), depends={}))
        self.assertEqual(result.current, ("distant",))
        self.assertEqual(result.job, "complete")
        self.assertEqual(result.status["distant"], "authorised_omission")
        self.assertEqual(result.omissions, (self.grant,))
