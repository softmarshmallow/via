//! Via Craft's offline geometry command (spec/craft.md §6).
//! The native child and the WASI command have identical standard streams.

mod cuts;
mod index;

use index::Index;
use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::io::{self, BufRead, Read, Write};

type Point = [f64; 3];

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "lowercase", deny_unknown_fields)]
enum Request {
    Cut {
        points: Vec<[f64; 2]>,
        loops: Vec<Vec<usize>>,
        split: bool,
    },
    Index {
        count: usize,
    },
    Ray {
        id: u64,
        origin: Point,
        direction: Point,
        limit: Option<f64>,
    },
    Nearest {
        id: u64,
        point: Point,
    },
    Overlap {
        id: u64,
        other: u64,
    },
    Release {
        id: u64,
    },
}

#[derive(Default)]
struct Session {
    serial: u64,
    indices: BTreeMap<u64, Index>,
}

fn check(point: Point) -> Result<Point, String> {
    if point.iter().any(|n| n.abs() > 1e30) {
        return Err("Point out of range. Use local coordinates in mm.".into());
    }
    Ok(point)
}

impl Session {
    fn get(&self, id: u64) -> Result<&Index, String> {
        self.indices
            .get(&id)
            .ok_or_else(|| format!("Unknown index {id}. Send the triangles again."))
    }

    fn answer(&mut self, request: Request, triangles: Vec<[Point; 3]>) -> Result<Value, String> {
        Ok(match request {
            Request::Cut {
                points,
                loops,
                split,
            } => json!(cuts::triangulate(points, loops, split)?),
            Request::Index { .. } => {
                let index = Index::new(triangles)?;
                self.serial += 1;
                self.indices.insert(self.serial, index);
                json!(self.serial)
            }
            Request::Ray {
                id,
                origin,
                direction,
                limit,
            } => {
                let limit = limit.unwrap_or(f64::MAX);
                let scale = direction.map(f64::abs).into_iter().fold(0.0, via_num::max);
                if scale == 0.0 || limit < 0.0 {
                    return Err("Give a nonzero direction and nonnegative ray length.".into());
                }
                let d = direction.map(|a| a / scale);
                let norm = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt();
                json!(self
                    .get(id)?
                    .ray(check(origin)?, d.map(|a| a / norm), limit))
            }
            Request::Nearest { id, point } => json!(self.get(id)?.nearest(check(point)?)),
            Request::Overlap { id, other } => json!(self.get(id)?.overlaps(self.get(other)?)),
            Request::Release { id } => {
                self.get(id)?;
                self.indices.remove(&id);
                Value::Null
            }
        })
    }
}

fn serve(mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut session = Session::default();
    let mut header = Vec::new();
    loop {
        header.clear();
        if input
            .by_ref()
            .take(16 << 20)
            .read_until(b'\n', &mut header)?
            == 0
        {
            return Ok(());
        }
        // A framing error cannot be recovered by guessing where the next binary block ends.
        if !header.ends_with(b"\n") {
            return Err(io::Error::other(
                "Expected a complete geometry request up to 16 MiB.",
            ));
        }
        let request: Request = serde_json::from_slice(&header)?;
        let mut triangles = Vec::new();
        if let Request::Index { count } = request {
            // Grow with actual input rather than allocating from an unchecked header.
            for _ in 0..count {
                let mut triangle = [[0.; 3]; 3];
                let mut bytes = [0; 72];
                input.read_exact(&mut bytes)?;
                for (value, chunk) in triangle.iter_mut().flatten().zip(bytes.as_chunks::<8>().0) {
                    *value = f64::from_le_bytes(*chunk);
                }
                triangles.push(triangle);
            }
        }
        let reply = match session.answer(request, triangles) {
            Ok(value) => json!({"ok": value}),
            Err(error) => json!({"error": error}),
        };
        serde_json::to_writer(&mut output, &reply)?;
        output.write_all(b"\n")?;
        output.flush()?;
    }
}

fn main() -> io::Result<()> {
    serve(io::stdin().lock(), io::BufWriter::new(io::stdout().lock()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn never_accept_an_incomplete_block() {
        let data = b"{\"op\":\"index\",\"count\":1}\nshort";
        let mut bytes = Vec::new();
        assert!(serve(&data[..], &mut bytes).is_err());
        assert!(bytes.is_empty());
    }

    #[test]
    fn report_stale_and_invalid_requests_without_losing_the_stream() {
        let data = b"{\"op\":\"release\",\"id\":42}\n{\"op\":\"index\",\"count\":0}\n";
        let mut bytes = Vec::new();
        serve(&data[..], &mut bytes).unwrap();
        let replies = String::from_utf8(bytes).unwrap();
        assert_eq!(replies.lines().count(), 2);
        assert!(replies.lines().all(|r| r.contains("\"error\"")));
    }
}
