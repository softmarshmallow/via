//! Constrained cap triangulation and coverage for overlapping strokes (craft.md §6).

use spade::{ConstrainedDelaunayTriangulation, Point2, Triangulation};

type Mesh = ConstrainedDelaunayTriangulation<Point2<f64>>;
type Point = [f64; 2];

#[derive(serde::Serialize)]
pub struct Cut {
    pub points: Vec<Point>,
    pub faces: Vec<[usize; 3]>,
    pub owners: Vec<Vec<usize>>,
}

pub fn triangulate(
    mut points: Vec<Point>,
    loops: Vec<Vec<usize>>,
    split: bool,
) -> Result<Cut, String> {
    let mut mesh = Mesh::new();
    let mut handles = Vec::with_capacity(points.len());
    // Spade numbers new vertices in insertion order. Keep duplicate input
    // slots intact when two strokes share a corner.
    let mut source = Vec::with_capacity(points.len());
    for (i, &[x, y]) in points.iter().enumerate() {
        let v = mesh
            .insert(Point2::new(x, y))
            .map_err(|e| format!("Invalid station {i} ({e:?}). Use finite local coordinates."))?;
        if v.index() == source.len() {
            source.push(i);
        } else if !split {
            return Err(format!(
                "Station {i} duplicates {}. Separate the stations.",
                source[v.index()]
            ));
        }
        handles.push(v);
    }
    if mesh.all_vertices_on_line() {
        return Err("Supply at least three noncollinear stations.".into());
    }

    let mut boundary = vec![None; mesh.num_undirected_edges()];
    let mut used = vec![None; source.len()];
    for (i, ring) in loops.iter().enumerate() {
        if ring.len() < 3 {
            return Err(format!(
                "Give contour {i} at least three distinct stations."
            ));
        }
        for &j in ring {
            let Some(v) = handles.get(j) else {
                return Err(format!(
                    "Contour {i} names missing station {j}. Check its indices."
                ));
            };
            if let Some(other) = used[v.index()].replace(i) {
                if !split || other == i {
                    return Err(format!(
                        "Contour {i} repeats station {j} of contour {other}. Separate the corners."
                    ));
                }
            }
        }
        for (&a, &b) in ring.iter().zip(ring.iter().cycle().skip(1)) {
            if split {
                mesh.add_constraint_and_split(handles[a], handles[b], |p| p);
                continue;
            }
            // One authored edge must remain one edge. More would also
            // split the mating rim, with no corresponding station there.
            let edges = mesh.try_add_constraint(handles[a], handles[b]);
            let [edge] = edges[..] else {
                return Err(format!("Contour {i} edge {a} to {b} meets another cut or station. Separate the cuts or reduce the bevel."));
            };
            boundary[edge.as_undirected().index()] = Some(i);
        }
    }

    for v in mesh.vertices().skip(source.len()) {
        source.push(points.len());
        let p = v.position();
        points.push([p.x, p.y]);
    }
    let faces: Vec<_> = mesh
        .inner_faces()
        .map(|face| face.vertices().map(|v| source[v.index()]))
        .collect();
    let owners = if split {
        stroke_interiors(&mesh, &points, &loops)?
    } else {
        interiors(&mesh, &boundary)
    };
    Ok(Cut {
        points,
        faces,
        owners,
    })
}

// Walk in from the exterior. Crossing a cut toggles membership. This keeps
// even very thin cap triangles independent of sampling and loop winding.
fn interiors(mesh: &Mesh, boundary: &[Option<usize>]) -> Vec<Vec<usize>> {
    let mut labels: Vec<Option<Vec<usize>>> = vec![None; mesh.num_all_faces()];
    labels[mesh.outer_face().index()] = Some(Vec::new());
    let mut todo: Vec<_> = mesh.convex_hull().collect();
    while let Some(edge) = todo.pop() {
        let Some(next) = edge.rev().face().as_inner() else {
            continue;
        };
        if labels[next.index()].is_some() {
            continue;
        }
        let mut owners = labels[edge.face().index()].clone().expect("visited face");
        if let Some(i) = boundary[edge.as_undirected().index()] {
            match owners.binary_search(&i) {
                Ok(position) => {
                    owners.remove(position);
                }
                Err(position) => owners.insert(position, i),
            }
        }
        labels[next.index()] = Some(owners);
        todo.extend(next.adjacent_edges());
    }
    mesh.inner_faces()
        .map(|face| labels[face.index()].take().expect("connected mesh"))
        .collect()
}

// Splitting a stroke can break an earlier stroke into new edges. Test the
// interiors of the resulting triangles against the original ink contours.
fn stroke_interiors(
    mesh: &Mesh,
    points: &[Point],
    loops: &[Vec<usize>],
) -> Result<Vec<Vec<usize>>, String> {
    let mut owners = Vec::with_capacity(mesh.num_inner_faces());
    let mut seen = vec![false; loops.len()];
    for face in mesh.inner_faces() {
        let mid = face.center();
        if !face
            .adjacent_edges()
            .iter()
            .all(|edge| edge.side_query(mid).is_on_left_side())
        {
            return Err("Cannot resolve a stroke cell. Use a local frame and separate nearly coincident cuts.".into());
        }
        let mut labels = Vec::new();
        for (i, ring) in loops.iter().enumerate() {
            if covers([mid.x, mid.y], points, ring) {
                labels.push(i);
                seen[i] = true;
            }
        }
        owners.push(labels);
    }
    if let Some(i) = seen.iter().position(|&present| !present) {
        return Err(format!(
            "Stroke {i} has no interior. Check its width and stations."
        ));
    }
    Ok(owners)
}

fn covers([x, y]: Point, points: &[Point], ring: &[usize]) -> bool {
    let mut inside = false;
    for (&a, &b) in ring.iter().zip(ring.iter().cycle().skip(1)) {
        let [x0, y0] = points[a];
        let [x1, y1] = points[b];
        if (y0 > y) != (y1 > y) && x < x0 + (y - y0) * (x1 - x0) / (y1 - y0) {
            inside = !inside;
        }
    }
    inside
}

#[cfg(test)]
mod tests {
    use super::*;

    fn area(cut: &Cut, keep: impl Fn(&[usize]) -> bool) -> f64 {
        cut.faces
            .iter()
            .zip(&cut.owners)
            .map(|(triangle, owners)| {
                let [[x, y], [u, v], [a, b]] = triangle.map(|i| cut.points[i]);
                let twice = (u - x) * (b - y) - (v - y) * (a - x);
                assert!(twice > 0.0);
                if keep(owners) {
                    twice / 2.0
                } else {
                    0.0
                }
            })
            .sum()
    }

    #[test]
    fn fine_cap_with_collinear_boundary_hole_and_free_station() {
        let points = vec![
            [0., 0.],
            [2., 0.],
            [4., 0.],
            [4., 0.57],
            [0., 0.57],
            [1., 0.2],
            [3., 0.2],
            [3., 0.3],
            [1., 0.3],
            [0.5, 0.2],
        ];
        let loops = vec![vec![0, 1, 2, 3, 4], vec![5, 6, 7, 8]];
        let run = || triangulate(points.clone(), loops.clone(), false).unwrap();
        let cut = run();
        assert_eq!(cut.points, points);
        assert_eq!(cut.faces, run().faces);
        for ring in &loops {
            for (&a, &b) in ring.iter().zip(ring.iter().cycle().skip(1)) {
                assert!(cut
                    .faces
                    .iter()
                    .any(|face| face.contains(&a) && face.contains(&b)));
            }
        }
        assert!(cut.faces.iter().any(|face| face.contains(&9)));
        assert!((area(&cut, |o| o == [0]) - 2.08).abs() < 1e-12);
        assert!((area(&cut, |o| o == [0, 1]) - 0.2).abs() < 1e-12);
        let mut reversed = loops;
        reversed[1].reverse();
        let cut = triangulate(points, reversed, false).unwrap();
        assert!((area(&cut, |o| o == [0]) - 2.08).abs() < 1e-12);
    }

    #[test]
    fn free_stations_use_the_convex_hull() {
        let points = vec![[0., 0.], [0., 2.], [2., 2.], [2., 0.], [1., 1.]];
        let cut = triangulate(points, vec![], false).unwrap();
        assert_eq!(cut.faces.len(), 4);
        assert!(cut.faces.iter().all(|face| face.contains(&4)));
        assert_eq!(area(&cut, |o| o.is_empty()), 4.);
    }

    #[test]
    fn ambiguous_constraints_are_rejected() {
        let points = vec![[0., 0.], [2., 0.], [2., 2.], [0., 2.]];
        for boundary in [
            vec![0, 2, 1, 3],
            vec![0, 1],
            vec![0, 1, 4],
            vec![0, 1, 2, 1],
        ] {
            assert!(triangulate(points.clone(), vec![boundary], false).is_err());
        }
        for bad in [[0., 0.], [1., 0.], [f64::NAN, 1.]] {
            let mut p = points.clone();
            p.push(bad);
            assert!(triangulate(p, vec![vec![0, 1, 2, 3]], false).is_err());
        }
        assert!(triangulate(vec![[0., 0.], [1., 1.], [2., 2.]], vec![], false).is_err());
    }

    #[test]
    fn split_strokes_require_a_resolvable_interior() {
        // The width is one binary64 step at this origin. The centre of
        // either triangle rounds onto an edge and could lose half the ink.
        let x = -18_014_398_509_481_984.;
        let points = vec![[x, 0.], [x - 4., 0.], [x - 4., 1.], [x, 1.]];
        assert!(triangulate(points, vec![vec![0, 1, 2, 3]], true).is_err());
        let flat = vec![[0., 0.], [1., 0.], [2., 0.], [0., 1.]];
        assert!(triangulate(flat, vec![vec![0, 1, 2]], true).is_err());
    }

    #[test]
    fn strokes_split_at_crossings_and_share_ink() {
        let points = vec![
            [0., 1.],
            [3., 1.],
            [3., 2.],
            [0., 2.],
            [1., 0.],
            [2., 0.],
            [2., 3.],
            [1., 3.],
        ];
        let loops = vec![vec![0, 1, 2, 3], vec![4, 5, 6, 7]];
        assert!(triangulate(points.clone(), loops.clone(), false).is_err());
        let cut = triangulate(points.clone(), loops.clone(), true).unwrap();
        assert_eq!(cut.points.len(), 12);
        assert_eq!(area(&cut, |o| !o.is_empty()), 5.);
        assert_eq!(area(&cut, |o| o == [0, 1]), 1.);
        let cut = triangulate(points[..4].repeat(2), loops, true).unwrap();
        assert_eq!(area(&cut, |o| o == [0, 1]), 3.);
    }
}
