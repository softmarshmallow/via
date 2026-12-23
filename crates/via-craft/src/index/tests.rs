use super::Index;

const UP: [f64; 3] = [0., 0., 1.];
const DOWN: [f64; 3] = [0., 0., -1.];

fn face(z: f64) -> [[f64; 3]; 3] {
    [[0., 0., z], [4., 0., z], [0., 4., z]]
}

#[test]
fn invalid_input_can_never_be_a_clear_result() {
    for triangles in [
        vec![],
        vec![face(0.), face(f64::NAN)],
        vec![face(0.), face(f64::INFINITY)],
        vec![face(0.), face(2e30)],
        vec![[[0.; 3], [1.; 3], [2.; 3]]],
    ] {
        assert!(Index::new(triangles).is_err());
    }
}

#[test]
fn either_winding_edges_and_endpoints() {
    let other = [[4., 4., 0.], [4., 0., 0.], [0., 4., 0.]];
    let sheet = Index::new(vec![face(0.), other]).unwrap();
    // Shared diagonal. The lower original index wins at equal distance.
    for (z, axis) in [(0.125, DOWN), (-0.125, UP)] {
        assert_eq!(
            sheet.ray([2., 2., z], axis, 0.125),
            Some(([2., 2., 0.], UP, 0, 0.125))
        );
        assert!(sheet.ray([2., 2., z], axis, 0.1249).is_none());
    }
    assert_eq!(
        sheet.ray([4., 4., 0.], UP, 0.),
        Some(([4., 4., 0.], DOWN, 1, 0.))
    );
    assert!(sheet.ray([2., 2., 0.], [1., 0., 0.], 10.).is_none());
    assert!(sheet.ray([4.0001, 3., 1.], DOWN, 2.).is_none());
    let endpoint = sheet.ray([0.1, 0.3, 0.3], DOWN, 0.3);
    assert_eq!(endpoint, Some(([0.1, 0.3, 0.], UP, 0, 0.3)));
    assert!(sheet
        .ray([0.1, 0.3, 0.3], DOWN, 0.29999999999999993)
        .is_none());
}

#[test]
fn nearest_includes_edges_and_corners() {
    let sheet = Index::new(vec![face(0.)]).unwrap();
    for (p, expected, distance) in [
        ([1., 1., 2.], [1., 1., 0.], 2.),
        ([3., 3., 0.], [2., 2., 0.], 2_f64.sqrt()),
        ([-1., -2., 2.], [0.; 3], 3.),
    ] {
        assert_eq!(sheet.nearest(p), Some((expected, UP, 0, distance)));
    }
}

#[test]
fn sloping_face_returns_the_winding_normal() {
    let inclined = Index::new(vec![[[0.; 3], [4., 0., 4.], [0., 4., 0.]]]).unwrap();
    let u = 1. / 2_f64.sqrt();
    let normal = [-u, 0., u];
    assert_eq!(
        inclined.nearest([0.5, 0.5, 2.5]),
        Some(([1.5, 0.5, 1.5], normal, 0, 2_f64.sqrt()))
    );
    assert_eq!(
        inclined.ray([0., 1., 7.], [0.6, 0., -0.8], 5.),
        Some(([3., 1., 3.], normal, 0, 5.))
    );
}

#[test]
fn segment_intersections_are_distinct_from_point_or_coplanar_contact() {
    let sheet = Index::new(vec![face(0.)]).unwrap();
    for (x, expected) in [(1., true), (2.9999, true), (3., false), (3.1, false)] {
        // Section at z=0 runs from (x,1) to (x+2,1).
        let cut = Index::new(vec![[[x, 1., -1.], [x, 1., 1.], [x + 4., 1., 1.]]]).unwrap();
        assert_eq!(sheet.overlaps(&cut), expected);
        assert_eq!(cut.overlaps(&sheet), expected);
    }
    assert!(!sheet.overlaps(&sheet));
    assert!(!sheet.overlaps(&Index::new(vec![face(0.0001)]).unwrap()));
}

#[test]
fn pruning_agrees_with_an_exhaustive_scan_in_input_order() {
    let heights: Vec<_> = (0..127).map(|i| f64::from(i * 71 % 43) / 8.).collect();
    let object = Index::new(heights.iter().copied().map(face).collect()).unwrap();
    for k in -9..180 {
        let z = f64::from(k) / 32.;
        let p = [1., 2., z];
        let closest = heights
            .iter()
            .enumerate()
            .min_by(|(_, a), (_, b)| (z - **a).abs().total_cmp(&(z - **b).abs()))
            .unwrap();
        assert_eq!(object.nearest(p).unwrap().2, closest.0);
        let first = heights
            .iter()
            .enumerate()
            .filter(|(_, h)| (0.0..=0.25).contains(&(z - **h)))
            .min_by(|(_, a), (_, b)| b.total_cmp(a));
        assert_eq!(
            object.ray(p, DOWN, 0.25).map(|hit| hit.2),
            first.map(|(i, _)| i)
        );
        let cut = Index::new(vec![[[1., 1., z], [1., 2., z], [1., 1., z - 0.125]]]).unwrap();
        assert_eq!(
            object.overlaps(&cut),
            heights.iter().any(|h| *h <= z && *h > z - 0.125)
        );
    }
}
