//! When two bodies only touch (`rules.md` 8.1, R80): the one overlap test of two footprints, for
//! instances, step and run members, scatters and pins alike.
//!
//! Two footprints overlap when a piece of their intersection is wider than [`TOUCH_MM`] in every
//! direction: its least width, the convex hull's narrowest extent across one of its edges, which
//! is the least distance one body must move to leave the other only touching it where the piece
//! is convex. A footprint's origin and each of its corners are rounded to the lattice, each moving
//! a side across itself by at most 0.71 mm, so two pieces laid edge to edge off the axes meet by
//! up to 2.83 mm: a strip that thin, however long, is a touch. A corner reaching 6 mm in is not.

use crate::overlay::{boolean, BoolOp};
use crate::pred::orient;
use crate::{Region, P};

/// Millimetres two bodies may meet by and still only touch (R80).
pub const TOUCH_MM: f64 = 3.0;

/// The least width of a set of points (mm): the convex hull's narrowest extent measured square
/// to one of its edges. 0 for points on one line.
pub fn least_width(points: &[P]) -> f64 {
    let mut pts: Vec<P> = points.to_vec();
    pts.sort_by_key(|p| (p.x, p.y));
    pts.dedup();
    if pts.len() < 3 {
        return 0.0;
    }
    // Monotone chain, exact turns.
    let mut hull: Vec<P> = Vec::with_capacity(pts.len() * 2);
    for pass in 0..2 {
        let start = hull.len();
        let iter: Box<dyn Iterator<Item = &P>> = if pass == 0 {
            Box::new(pts.iter())
        } else {
            Box::new(pts.iter().rev())
        };
        for &p in iter {
            while hull.len() >= start + 2
                && orient(hull[hull.len() - 2], hull[hull.len() - 1], p) <= 0
            {
                hull.pop();
            }
            hull.push(p);
        }
        hull.pop();
    }
    if hull.len() < 3 {
        return 0.0;
    }
    let n = hull.len();
    let mut best = f64::INFINITY;
    for k in 0..n {
        let (a, b) = (hull[k], hull[(k + 1) % n]);
        let (ex, ey) = ((b.x - a.x) as f64, (b.y - a.y) as f64);
        let len = via_num::hypot(ex, ey);
        if len == 0.0 {
            continue;
        }
        let far = hull
            .iter()
            .map(|q| (ex * (q.y - a.y) as f64 - ey * (q.x - a.x) as f64).abs() / len)
            .fold(0.0_f64, via_num::max);
        best = via_num::min(best, far);
    }
    best
}

/// Whether two bodies' footprints overlap (`rules.md` 8.1, R80): a piece of their intersection
/// has area and a least width over [`TOUCH_MM`]. An intersection that cannot be computed counts
/// as an overlap, as the strict test before R80 failed it.
pub fn bodies_overlap(a: &Region, b: &Region) -> bool {
    if a.is_empty() || b.is_empty() {
        return false;
    }
    let (Some((amin, amax)), Some((bmin, bmax))) = (a.bbox(), b.bbox()) else {
        return false;
    };
    if amax.x <= bmin.x || bmax.x <= amin.x || amax.y <= bmin.y || bmax.y <= amin.y {
        return false;
    }
    let Ok(r) = boolean(BoolOp::Intersection, &[a.clone(), b.clone()]) else {
        return true;
    };
    r.pieces
        .iter()
        .any(|p| p.twice_area() > 0 && least_width(&p.shell) > TOUCH_MM)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rect(x0: i64, y0: i64, x1: i64, y1: i64) -> Region {
        Region::from_ring(vec![
            P::new(x0, y0),
            P::new(x1, y0),
            P::new(x1, y1),
            P::new(x0, y1),
        ])
    }

    #[test]
    fn a_strip_three_mm_wide_touches_and_four_overlaps() {
        let a = rect(0, 0, 8000, 6000);
        assert!(!bodies_overlap(&a, &rect(7997, 0, 16000, 6000)));
        assert!(bodies_overlap(&a, &rect(7996, 0, 16000, 6000)));
        assert!(!bodies_overlap(&a, &rect(8000, 0, 16000, 6000)));
    }

    #[test]
    fn a_corner_reaching_six_mm_in_overlaps() {
        // A wedge: 6 mm deep at one end, nothing at the other, 6 m long (the review's case).
        let a = rect(0, 0, 8000, 6000);
        let b = Region::from_ring(vec![
            P::new(7994, 0),
            P::new(16000, 0),
            P::new(16000, 6000),
            P::new(8000, 6000),
        ]);
        assert!(bodies_overlap(&a, &b));
    }

    #[test]
    fn a_square_joined_to_a_long_seam_overlaps() {
        // Its hull is wide where an average of area over perimeter read 2.94 mm (the review's case).
        let s = Region::from_ring(vec![
            P::new(0, 0),
            P::new(20000, 0),
            P::new(20000, 1),
            P::new(200, 1),
            P::new(200, 200),
            P::new(0, 200),
        ]);
        let wide = rect(0, 0, 20000, 200);
        assert!(bodies_overlap(&s, &wide));
        assert!(!bodies_overlap(&rect(0, 0, 20000, 1), &wide)); // the seam alone is a touch
    }

    #[test]
    fn least_width_of_a_rectangle_is_its_short_side() {
        assert!((least_width(&rect(0, 0, 8000, 6000).pieces[0].shell) - 6000.0).abs() < 1e-9);
    }
}
