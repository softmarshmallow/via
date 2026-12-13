"""Rock exterior topology, ground and named locality on artificial terrain."""

from collections import Counter
from dataclasses import replace
import unittest

if not __package__:
    __package__ = 'lib.land'

from .rock import RockStation, RouteExclusion, plan_rock
from .rock_surface import RockSurfaceOptions, build_rock_surface

STATIONS = tuple(
    RockStation(f's{i}', (i * 3560, y), rise, face, back)
    for i, (y, rise, face, back) in enumerate((
        (0, 1450, 1050, 1300), (430, 2300, 1310, 1650),
        (590, 2700, 1490, 1420), (1100, 2050, 1290, 1400),
        (1250, 1790, 970, 1000),
    ))
)


def ground(points):
    return [x // 80 + y // 60 for x, y in points]


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def section_mesh(surface, section_id):
    section = next(section for section in surface.sections if section.id == section_id)
    return tuple(
        (tuple(tuple(value - origin for value, origin in zip(surface.vertices[i], section.origin_mm))
               for i in face.indices), replace(face, indices=(0, 1, 2)))
        for face in (surface.faces[i] for i in section.face_indices)
    )


class RockSurfaceTest(unittest.TestCase):
    def setUp(self):
        self.design = plan_rock(STATIONS, ground, seed=7, dip_permille=-280)
        self.assertTrue(self.design.passed, self.design.diagnostics)

    def shell(self, **changes):
        return build_rock_surface(self.design, options=RockSurfaceOptions(**changes), heights=ground)

    def test_modes_weld_and_have_distinct_geometry(self):
        outputs = [self.shell(mode=mode) for mode in ('continuous', 'jointed', 'hybrid')]
        for surface in outputs:
            self.assertTrue(surface.passed, surface.diagnostics)
            self.assertEqual(len(surface.vertices), len(set(surface.vertices)))
            self.assertEqual(len(surface.vertex_strata), len(surface.vertices))
            self.assertTrue(any(stratum % 1000 for stratum in surface.vertex_strata))
            self.assertEqual({f.kind for f in surface.faces}, {'top', 'bottom', 'side'})
            incidences = Counter()
            for face in surface.faces:
                a, b, c = (surface.vertices[i] for i in face.indices)
                ab, ac = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
                self.assertTrue(any(ab[i - 1] * ac[i] - ab[i] * ac[i - 1] for i in range(3)))
                if face.kind in ('top', 'bottom'):
                    self.assertGreater(cross(a, b, c) * (1 if face.kind == 'top' else -1), 0)
                for edge in zip(face.indices, (*face.indices[1:], face.indices[0])):
                    incidences[edge] += 1
                self.assertTrue(0 <= face.layer <= 2)
                for value in (face.bedding, face.fracture, face.exposure, face.ground_contact, face.crevice):
                    self.assertLessEqual(0, value)
                    self.assertLessEqual(value, 1000)
            self.assertTrue(all(count == 1 == incidences[(b, a)]
                                for (a, b), count in incidences.items()))
        self.assertEqual(len({out.vertices for out in outputs}), 3)
        self.assertFalse(any(f.fracture for f in outputs[0].faces))
        self.assertTrue(any(f.fracture > 300 for f in outputs[1].faces))
        self.assertTrue(any(f.bedding > 300 for f in outputs[2].faces))
        self.assertTrue(any(f.crevice > 300 for f in outputs[2].faces))

    def test_deterministic_and_translation_at_large_coordinates(self):
        axes = (2**58, -2**59, 2**60)
        translated_stations = tuple(
            replace(station, crest_mm=tuple(a + b for a, b in zip(station.crest_mm, axes)))
            for station in STATIONS
        )

        def translated_ground(points):
            return [z + axes[2] for z in ground(tuple((x - axes[0], y - axes[1]) for x, y in points))]

        moved = plan_rock(translated_stations, translated_ground, seed=7, dip_permille=-280)
        sample = self.shell(seed=97)
        translated = build_rock_surface(moved, options=RockSurfaceOptions(seed=97), heights=translated_ground)
        self.assertTrue(translated.passed, translated.diagnostics)
        self.assertEqual(sample, self.shell(seed=97))
        self.assertNotEqual(sample.vertices, self.shell(seed=370).vertices)
        self.assertEqual(sample.faces, translated.faces)
        self.assertEqual(sample.vertex_strata, translated.vertex_strata)
        self.assertEqual(sample.vertices, tuple(tuple(v - offset for v, offset in zip(vertex, axes))
                                                for vertex in translated.vertices))

    def test_distant_station_and_route_edits_leave_section_mesh_local(self):
        sample = self.shell()
        changed = (replace(STATIONS[0], rise_mm=2000), *STATIONS[1:])
        changed_plan = plan_rock(changed, ground, seed=7, dip_permille=-280)
        changed_surface = build_rock_surface(changed_plan, heights=ground)
        self.assertTrue(changed_surface.passed, changed_surface.diagnostics)
        self.assertNotEqual(section_mesh(sample, ('s0', 's1')), section_mesh(changed_surface, ('s0', 's1')))
        for section in sample.sections[1:]:
            self.assertEqual(section_mesh(sample, section.id), section_mesh(changed_surface, section.id))
        track = RouteExclusion('near west toe', ((300, -970), (850, -950)), 170)
        route_plan = plan_rock(STATIONS, ground, seed=7, dip_permille=-280, routes=(track,))
        trimmed = build_rock_surface(route_plan, heights=ground)
        self.assertTrue(trimmed.passed, trimmed.diagnostics)
        self.assertIn('route_trimmed', [d.code for d in trimmed.diagnostics])
        self.assertEqual(section_mesh(sample, ('s2', 's3')), section_mesh(trimmed, ('s2', 's3')))

    def test_selected_sections_reassemble_with_the_same_interface(self):
        whole = self.shell(seed=97)
        west_ids = tuple(section.id for section in whole.sections[:2])
        east_ids = tuple(section.id for section in whole.sections[2:])
        queried = []

        def checked_ground(points):
            queried.extend(points)
            return ground(points)

        west = build_rock_surface(self.design, section_ids=reversed(west_ids),
                                  options=RockSurfaceOptions(seed=97), heights=checked_ground)
        east = build_rock_surface(self.design, section_ids=east_ids,
                                  options=RockSurfaceOptions(seed=97), heights=ground)
        self.assertTrue(west.passed, west.diagnostics)
        self.assertTrue(east.passed, east.diagnostics)
        self.assertLessEqual(max(x for x, _ in queried), STATIONS[2].crest_mm[0])
        self.assertEqual(tuple(f.id for f in (*west.sections, *east.sections)),
                         tuple(f.id for f in whole.sections))
        for part in (west, east):
            for section in part.sections:
                self.assertEqual(section_mesh(part, section.id), section_mesh(whole, section.id))
        seam = set(west.vertices) & set(east.vertices)
        self.assertGreater(len(seam), 10)
        self.assertTrue(all(x == STATIONS[2].crest_mm[0] for x, _, _ in seam))
        self.assertEqual(set(west.vertices) | set(east.vertices), set(whole.vertices))
        with self.assertRaisesRegex(ValueError, 'Unknown rock surface section'):
            build_rock_surface(self.design, section_ids=(('s0', 's2'),))
        with self.assertRaisesRegex(ValueError, 'selected twice'):
            build_rock_surface(self.design, section_ids=(west_ids[0], west_ids[0]))

    def test_mixed_sampling_uses_the_same_explicit_seam(self):
        seam_x = STATIONS[2].crest_mm[0]
        seams = []
        for section, step in ((('s1', 's2'), 240), (('s2', 's3'), 550)):
            shell = build_rock_surface(self.design, heights=ground, section_ids=(section,),
                                       options=RockSurfaceOptions(sample_step_mm=step, seam_step_mm=280))
            self.assertTrue(shell.passed, shell.diagnostics)
            seams.append({v: stratum for v, stratum in zip(shell.vertices, shell.vertex_strata) if v[0] == seam_x})
        self.assertGreater(len(seams[0]), 20)
        self.assertEqual(*seams)

    def test_dip_repositions_the_exposed_bedding(self):
        dipping = plan_rock(STATIONS, ground, seed=7, dip_permille=460)
        self.assertEqual(self.design.footprint_mm, dipping.footprint_mm)
        previous, revised = self.shell(), build_rock_surface(dipping, heights=ground)
        self.assertTrue(revised.passed, revised.diagnostics)
        self.assertNotEqual(previous.vertices, revised.vertices)
        signs = []
        for surface in (previous, revised):
            # Positive dip raises the bed towards the back. On this design the
            # strongest exposure of its underlying layer shifts towards the face.
            ys = [sum(surface.vertices[i][1] for i in f.indices) / 3
                  for f in surface.faces if f.section_id == ('s2', 's3') and
                  f.kind == 'top' and f.bedding > 650 and f.layer == 0]
            self.assertTrue(ys)
            signs.append(sum(ys) / len(ys))
        self.assertGreater(signs[0] - signs[1], 130)

    def test_ground_contact_rejects_an_underside_that_misses_the_probes(self):
        probe_points = {p.xy_mm for zone in self.design.contact.bearing for p in zone.samples}
        column_points = {c.xy_mm for station in self.design.sections for c in station.columns}

        def ground_between_probes(points):
            return [z if point in probe_points else z + 210
                    for point, z in zip(points, ground(points))]

        shelf = build_rock_surface(self.design, heights=ground_between_probes)
        self.assertFalse(shelf.passed)
        self.assertEqual(shelf.diagnostics[-1].code, 'surface_gap')

        def changed_probes(points):
            return [z + 1 if point in probe_points - column_points else z
                    for point, z in zip(points, ground(points))]

        self.assertEqual(build_rock_surface(self.design, heights=changed_probes).diagnostics[-1].code,
                         'ground_changed')

    def test_reversed_crest_and_a_single_layer(self):
        design = plan_rock(tuple(reversed(STATIONS)), ground, seed=7, layer_breaks_permille=())
        self.assertTrue(design.passed, design.diagnostics)
        shell = build_rock_surface(design, heights=ground)
        self.assertTrue(shell.passed, shell.diagnostics)
        self.assertEqual(set(shell.vertex_strata), {0})
        self.assertEqual({f.layer for f in shell.faces}, {0})
        self.assertEqual({f.bedding for f in shell.faces}, {0})
        self.assertTrue(all(cross(*(shell.vertices[i] for i in f.indices)) > 0
                            for f in shell.faces if f.kind == 'top'))
        positions = set(shell.vertices)
        for section in design.sections:
            for column in section.columns:
                at_column = [v for v in positions if v[:2] == column.xy_mm]
                self.assertEqual({v[2] for v in at_column},
                                 {column.layer_bounds_mm[0], column.layer_bounds_mm[-1]})

    def test_continuous_ledge_relief_ends_within_a_long_span(self):
        stations = (RockStation('left', (0, 0), 2400, 1100, 1250),
                    RockStation('right', (14000, 160), 2300, 1100, 1250))
        design = plan_rock(stations, ground, seed=17, dip_permille=-230)
        self.assertTrue(design.passed, design.diagnostics)
        surface = build_rock_surface(design, options=RockSurfaceOptions(mode='continuous', seed=17,
                                     relief_depth_mm=0, ledge_length_mm=2400), heights=ground)
        self.assertTrue(surface.passed, surface.diagnostics)
        bins = {}
        for face in surface.faces:
            if face.kind == 'top':
                x = sum(surface.vertices[i][0] for i in face.indices) // 3
                bins[x // 350] = max(bins.get(x // 350, 0), face.crevice)
        self.assertGreater(sum(peak > 100 for peak in bins.values()), 2)
        self.assertGreater(sum(peak == 0 for peak in bins.values()), 2)
        self.assertEqual({face.fracture for face in surface.faces}, {0})

    def test_continuing_beds_hold_crest_toe_and_sparse_lattice_seams(self):
        # The central station has only two primitive lattice steps on each side.
        # A bedding crossing inside an unsampleable interval still needs to
        # carry relief through the exact shared station profile.
        stations = (
            RockStation('west', (0, 0), 2600, 1150, 1210, (0, 1)),
            RockStation('seam', (3300, 150), 2600, 1000, 1000, (1, 500)),
            RockStation('east', (6500, 300), 2600, 1150, 1150, (0, 1)),
        )
        design = plan_rock(stations, ground, seed=51, dip_permille=-110, layer_breaks_permille=(300, 625))
        self.assertTrue(design.passed, design.diagnostics)
        options = RockSurfaceOptions(mode='continuous', seed=31, seam_step_mm=190, ledge_depth_mm=480,
                                     relief_depth_mm=0, bedding_continuity_permille=850)
        base = build_rock_surface(design, heights=ground, options=replace(options, bedding_continuity_permille=0))
        whole = build_rock_surface(design, heights=ground, options=options)
        self.assertTrue(base.passed, base.diagnostics)
        self.assertTrue(whole.passed, whole.diagnostics)
        seam_xy = {column.xy_mm for column in design.sections[1].columns}
        matches = []
        tails = []
        for section_id, step in ((('west', 'seam'), 240), (('seam', 'east'), 530)):
            part = build_rock_surface(design, heights=ground, section_ids=(section_id,),
                                      options=replace(options, sample_step_mm=step))
            self.assertTrue(part.passed, part.diagnostics)
            matches.append({v: stratum for v, stratum in zip(part.vertices, part.vertex_strata) if v[:2] in seam_xy})
            tails.append([face for face in part.faces if face.kind == 'top' and face.crevice > 0
                          and any(part.vertices[i][:2] in seam_xy for i in face.indices)])
        self.assertEqual(*matches)
        self.assertTrue(all(tails))
        original = design.sections[1].columns
        for index in (0, 2, 4):
            x, y = original[index].xy_mm
            self.assertIn((x, y, original[index].layer_bounds_mm[-1]), matches[0])
        for index in (1, 3):
            xy = original[index].xy_mm
            self.assertLessEqual(max(v[2] for v in matches[0] if v[:2] == xy), original[index].layer_bounds_mm[-1])
        self.assertTrue(any(max(v[2] for v in matches[0] if v[:2] == original[i].xy_mm)
                            < original[i].layer_bounds_mm[-1] for i in (1, 3)))
        self.assertNotEqual(base.vertices, whole.vertices)
        edges = Counter((a, b) for face in whole.faces for a, b in zip(face.indices, (*face.indices[1:], face.indices[0])))
        self.assertTrue(all(count == 1 == edges[b, a] for (a, b), count in edges.items()))
        self.assertEqual(whole, build_rock_surface(design, heights=ground, options=options))
        jointed = replace(options, mode='jointed')
        self.assertEqual(build_rock_surface(design, heights=ground, options=jointed),
                         build_rock_surface(design, heights=ground,
                                            options=replace(jointed, bedding_continuity_permille=0)))

    def test_authored_cross_profile_is_sampled_before_relief_and_face_measurement(self):
        def flat(points):
            return [0] * len(points)

        stations = tuple(RockStation(name, (x, 0), 3000, 2000, 3400)
                         for name, x in (('west', 0), ('seam', 4400), ('east', 8800)))
        plan = plan_rock(stations, flat, seed=11)
        self.assertTrue(plan.passed, plan.diagnostics)
        options = RockSurfaceOptions(mode='continuous', sample_step_mm=420, seam_step_mm=320,
                                     ledge_depth_mm=0, relief_depth_mm=0, cross_profile_sides=('face',),
                                     cross_profile=((0, 0), (250, 500), (650, 500), (1000, 1000)))
        shape = build_rock_surface(plan, heights=flat, options=options)
        default = build_rock_surface(plan, heights=flat, options=replace(options, cross_profile=None))
        self.assertTrue(shape.passed, shape.diagnostics)
        values = dict(zip(shape.vertices, shape.vertex_strata))
        # Two physical crossings on opposite sides of the plan's 50% shoulder.
        self.assertEqual(values[(4400, -1500, 1500)], 1000)
        self.assertEqual(values[(4400, -700, 1500)], 1000)
        self.assertEqual(values[(4400, 0, 3000)], 2000)
        self.assertIn((4400, -2000, 0), values)
        self.assertIn((4400, 3400, 0), values)
        self.assertEqual({p for p in shape.vertices if p[1] > 0}, {p for p in default.vertices if p[1] > 0})
        measured = [f for f in shape.faces if f.kind == 'top'
                    and all(-1500 <= shape.vertices[i][1] <= -700 for i in f.indices)]
        self.assertTrue(measured)
        self.assertTrue(all(f.layer == 1 and f.exposure == 1000 for f in measured))

    def test_authored_cross_profile_mixed_resolution_and_dip_cuts(self):
        options = RockSurfaceOptions(cross_profile=((0, 0), (210, 390), (590, 410), (1000, 1000)),
                                     seam_step_mm=320, bedding_continuity_permille=650)
        shells = []
        seam = STATIONS[2].crest_mm[0]
        for section, step in ((('s1', 's2'), 250), (('s2', 's3'), 530)):
            shell = build_rock_surface(self.design, heights=ground, section_ids=(section,),
                                       options=replace(options, sample_step_mm=step))
            self.assertTrue(shell.passed, shell.diagnostics)
            shells.append({p: value for p, value in zip(shell.vertices, shell.vertex_strata) if p[0] == seam})
        self.assertGreater(len(shells[0]), 15)
        self.assertEqual(*shells)
        revised = plan_rock(STATIONS, ground, seed=7, dip_permille=450)
        a = build_rock_surface(self.design, heights=ground, options=options)
        b = build_rock_surface(revised, heights=ground, options=options)
        self.assertTrue(a.passed and b.passed, (a.diagnostics, b.diagnostics))
        self.assertNotEqual(a.vertices, b.vertices)
        self.assertNotEqual(a.vertex_strata, b.vertex_strata)

    def test_malformed_cross_profile_is_rejected(self):
        for profile in (
            (), ((0, 0), (950, 1000)), ((0, 0), (500, 610), (500, 650), (1000, 1000)),
            ((0, 0), (500, 700), (700, 550), (1000, 1000)),
            ((0, 0), (420, 1001), (1000, 1000)), ((0, 0), (420, False), (1000, 1000)),
        ):
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, 'cross_profile'):
                build_rock_surface(self.design, options=RockSurfaceOptions(cross_profile=profile))
        with self.assertRaisesRegex(ValueError, 'cross_profile_sides'):
            build_rock_surface(self.design, options=RockSurfaceOptions(cross_profile_sides=('near',)))

    def test_bad_plan_options_and_heights(self):
        bad = plan_rock(STATIONS, lambda points: [None] * len(points))
        self.assertEqual(build_rock_surface(bad).diagnostics, bad.diagnostics)
        for options in (
            RockSurfaceOptions(mode='noise'), RockSurfaceOptions(sample_step_mm=0),
            RockSurfaceOptions(seed=True), RockSurfaceOptions(joint_width_mm=2500),
            RockSurfaceOptions(bedding_continuity_permille=1001),
        ):
            with self.assertRaises(ValueError):
                build_rock_surface(self.design, options=options)
        for callback, diagnostic in ((lambda points: [None] * len(points), 'missing_ground'),
                                     (lambda points: [z + 1 for z in ground(points)], 'ground_changed')):
            result = build_rock_surface(self.design, heights=callback)
            self.assertFalse(result.passed)
            self.assertEqual(result.vertices, ())
            self.assertIn(diagnostic, [d.code for d in result.diagnostics])
        with self.assertRaisesRegex(ValueError, 'heights in request order'):
            build_rock_surface(self.design, heights=lambda points: ())


if __name__ == '__main__':
    unittest.main()
