//! Queries on delivered triangles in drawing millimetres (spec/craft.md §6).
//! Median splits bound the depth even when many triangle centres coincide.
//! Only the index array moves. Triangle numbers always refer to the input.

use std::ops::Range;
use via_num::{clamp, max, min};

type Point = [f64; 3];
type Triangle = [Point; 3];
pub type Hit = (Point, Point, usize, f64);

fn sub(a: Point, b: Point) -> Point {
    std::array::from_fn(|i| a[i] - b[i])
}

fn along(a: Point, v: Point, t: f64) -> Point {
    std::array::from_fn(|i| a[i] + v[i] * t)
}

fn dot(a: Point, b: Point) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn length(v: Point) -> f64 {
    dot(v, v).sqrt()
}

fn cross(a: Point, b: Point) -> Point {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

fn normal([a, b, c]: Triangle) -> Point {
    cross(sub(b, a), sub(c, a))
}

fn major(v: Point) -> usize {
    (1..3).fold(0, |a, b| if v[b].abs() > v[a].abs() { b } else { a })
}

struct Bounds {
    lo: Point,
    hi: Point,
}

impl Bounds {
    fn intersects(&self, other: &Self) -> bool {
        (0..3).all(|i| self.lo[i] <= other.hi[i] && other.lo[i] <= self.hi[i])
    }

    fn ray(&self, p: Point, dir: Point, limit: f64) -> Option<f64> {
        let (mut near, mut far) = (0., limit);
        for i in 0..3 {
            if dir[i] == 0. {
                if p[i] < self.lo[i] || p[i] > self.hi[i] {
                    return None;
                }
            } else {
                let a = (self.lo[i] - p[i]) / dir[i];
                let b = (self.hi[i] - p[i]) / dir[i];
                near = max(near, min(a, b));
                far = min(far, max(a, b));
                if near > far {
                    return None;
                }
            }
        }
        Some(near)
    }

    fn distance(&self, p: Point) -> f64 {
        let q = std::array::from_fn(|i| clamp(p[i], self.lo[i], self.hi[i]));
        length(sub(p, q))
    }
}

// Project parallel to the ray, dropping its strongest axis. Adjacent
// triangles evaluate their shared edge with the same two products, even
// when the other vertices and the two windings differ.
fn ray_hit(tri: Triangle, origin: Point, dir: Point) -> Option<(Point, f64)> {
    let k = major(dir);
    let i = (k + 1) % 3;
    let j = (k + 2) % 3;
    let [a, b, c] = tri.map(|v| {
        let p = sub(v, origin);
        let depth = p[k] / dir[k];
        [p[i] - dir[i] * depth, p[j] - dir[j] * depth, depth]
    });
    let det = |u: Point, v: Point| u[0] * v[1] - u[1] * v[0];
    let (u, v, w) = (det(b, c), det(c, a), det(a, b));
    if (u < 0. || v < 0. || w < 0.) && (u > 0. || v > 0. || w > 0.) {
        return None;
    }
    let sum = u + v + w;
    if sum == 0. || dot(normal(tri), dir) == 0. {
        return None;
    }
    // Interpolate differences so a face at the ray's limiting depth
    // returns that exact distance, even with non-binary weights.
    let t = a[2] + (v * (b[2] - a[2]) + w * (c[2] - a[2])) / sum;
    (t >= 0.).then(|| (along(origin, dir, t), t))
}

// Orthogonal projection is closest if it lies inside all three directed
// edges. Otherwise the minimum lies on one of the closed segments.
fn closest(tri: Triangle, p: Point) -> (Point, f64) {
    let n = normal(tri);
    let [a, b, c] = tri;
    let edges = [(a, b), (b, c), (c, a)];
    let mut best = (a, length(sub(p, a)));
    let mut inside = true;
    for (start, end) in edges {
        let edge = sub(end, start);
        let v = sub(p, start);
        inside &= dot(cross(edge, v), n) >= 0.;
        let q = along(start, edge, clamp(dot(v, edge) / dot(edge, edge), 0., 1.));
        let distance = length(sub(p, q));
        if distance < best.1 {
            best = (q, distance);
        }
    }
    if inside {
        let q = along(p, n, dot(sub(a, p), n) / dot(n, n));
        return (q, length(sub(p, q)));
    }
    best
}

// Cut both triangles by the other's plane. The common line has a nonzero
// component on its major axis, so interval overlap there suffices.
fn section(tri: Triangle, origin: Point, n: Point, axis: usize) -> (f64, f64) {
    let d = tri.map(|p| dot(n, sub(p, origin)));
    let (mut lo, mut hi) = (f64::MAX, f64::MIN);
    for i in 0..3 {
        let j = (i + 1) % 3;
        let (a, b) = (d[i], d[j]);
        let (x, y) = (tri[i][axis], tri[j][axis]);
        let t = if a == 0. {
            x
        } else if (a < 0. && b > 0.) || (a > 0. && b < 0.) {
            (a * y - b * x) / (a - b)
        } else {
            continue;
        };
        lo = min(lo, t);
        hi = max(hi, t);
    }
    (lo, hi)
}

fn overlaps(a: Triangle, b: Triangle) -> bool {
    let (na, nb) = (normal(a), normal(b));
    let line = cross(na, nb);
    let axis = major(line);
    if line[axis] == 0. {
        return false;
    }
    let (a0, a1) = section(a, b[0], nb, axis);
    let (b0, b1) = section(b, a[0], na, axis);
    max(a0, b0) < min(a1, b1)
}

struct Node {
    bounds: Bounds,
    span: Range<usize>,
    children: Option<Box<[Node; 2]>>,
}

impl Node {
    fn build(faces: &[Triangle], ids: &mut [usize], start: usize) -> Self {
        let span = start..start + ids.len();
        let mut lo = faces[ids[0]][0];
        let mut hi = lo;
        for &id in ids.iter() {
            for p in faces[id] {
                for i in 0..3 {
                    lo[i] = min(lo[i], p[i]);
                    hi[i] = max(hi[i], p[i]);
                }
            }
        }
        let children = (ids.len() > 8).then(|| {
            let axis = major(sub(hi, lo));
            let centre = |i: usize| {
                let [a, b, c] = faces[i];
                a[axis] + b[axis] + c[axis]
            };
            let mid = ids.len() / 2;
            ids.select_nth_unstable_by(mid, |&i, &j| {
                centre(i).total_cmp(&centre(j)).then(i.cmp(&j))
            });
            let (left, right) = ids.split_at_mut(mid);
            Box::new([
                Self::build(faces, left, start),
                Self::build(faces, right, start + mid),
            ])
        });
        Self {
            bounds: Bounds { lo, hi },
            span,
            children,
        }
    }
}

pub struct Index {
    faces: Vec<Triangle>,
    ids: Vec<usize>,
    root: Node,
}

impl Index {
    pub fn new(faces: Vec<Triangle>) -> Result<Self, String> {
        if faces.is_empty() {
            return Err("Missing triangles. Supply the delivered faces.".into());
        }
        for (i, &tri) in faces.iter().enumerate() {
            if !tri
                .iter()
                .flatten()
                .all(|v| v.is_finite() && v.abs() <= 1e30)
            {
                return Err(format!(
                    "Triangle {i} needs finite coordinates within ±1e30 mm. Check units."
                ));
            }
            if length(normal(tri)) == 0. {
                return Err(format!(
                    "Triangle {i} has no measurable area. Restore the face or increase precision."
                ));
            }
        }
        let mut ids: Vec<_> = (0..faces.len()).collect();
        let root = Node::build(&faces, &mut ids, 0);
        Ok(Self { faces, ids, root })
    }

    fn search(
        &self,
        bound: impl Fn(&Bounds) -> Option<f64>,
        test: impl Fn(Triangle) -> Option<(Point, f64)>,
        limit: f64,
    ) -> Option<Hit> {
        let mut result = None;
        let mut best = (limit, usize::MAX);
        let mut pending = vec![(&self.root, bound(&self.root.bounds)?)];
        while let Some((node, distance)) = pending.pop() {
            if distance > best.0 {
                continue;
            }
            if let Some(children) = &node.children {
                let [l, r] = children.as_ref();
                match (bound(&l.bounds), bound(&r.bounds)) {
                    (Some(a), Some(b)) if a < b => pending.extend([(r, b), (l, a)]),
                    (Some(a), Some(b)) => pending.extend([(l, a), (r, b)]),
                    (Some(a), None) => pending.push((l, a)),
                    (None, Some(b)) => pending.push((r, b)),
                    _ => {}
                }
                continue;
            }
            for &id in &self.ids[node.span.clone()] {
                let tri = self.faces[id];
                if let Some((point, d)) = test(tri) {
                    if (d, id) < best {
                        let n = normal(tri);
                        let size = length(n);
                        result = Some((point, n.map(|x| x / size), id, d));
                        best = (d, id);
                    }
                }
            }
        }
        result
    }

    pub fn ray(&self, origin: Point, direction: Point, limit: f64) -> Option<Hit> {
        self.search(
            |b| b.ray(origin, direction, limit),
            |t| ray_hit(t, origin, direction),
            limit,
        )
    }

    pub fn nearest(&self, p: Point) -> Option<Hit> {
        self.search(|b| Some(b.distance(p)), |t| Some(closest(t, p)), f64::MAX)
    }

    pub fn overlaps(&self, other: &Self) -> bool {
        let mut pending = vec![(&self.root, &other.root)];
        while let Some((a, b)) = pending.pop() {
            if !a.bounds.intersects(&b.bounds) {
                continue;
            }
            match (&a.children, &b.children) {
                (Some(children), _) if a.span.len() >= b.span.len() => {
                    pending.extend(children.iter().map(|n| (n, b)));
                }
                (_, Some(children)) => pending.extend(children.iter().map(|n| (a, n))),
                _ => {
                    for &i in &self.ids[a.span.clone()] {
                        for &j in &other.ids[b.span.clone()] {
                            if overlaps(self.faces[i], other.faces[j]) {
                                return true;
                            }
                        }
                    }
                }
            }
        }
        false
    }
}

#[cfg(test)]
mod tests;
