//! The door a web page uses: build a world from its files and hand the result back.
//!
//! `load` and `build` are via's own, unchanged; this file only passes bytes in and out. Compiled
//! for `wasm32-wasip1`, the engine's file reads go to the page, which keeps the files in memory.
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

/// `[u32 json length][json, padded to 4 bytes][f32 ...]`. The JSON gives each field's place in the floats.
pub fn run(world: &str, lib: &str) -> Vec<u8> {
    let load = via_doc::LoadOptions {
        lib_roots: vec![PathBuf::from(lib)],
        via_lib: None,
        shipped_root: None,
        changes: vec![],
    };
    let loaded = via_doc::load(Path::new(world), 0, &load);
    let mut notes: Vec<Value> = loaded.records.iter().filter_map(note).collect();
    let Some(merged) = loaded.world else {
        return pack(json!({ "ok": false, "notes": notes }), &[]);
    };
    let options = via_model::Options::from_load(Path::new(world), &load);
    let built = via_model::build(&merged, &options, None);
    notes.extend(built.diagnostics.iter().filter_map(|d| note(&d.emit(&merged))));

    let mut floats: Vec<f32> = Vec::new();
    let mut fields = serde_json::Map::new();
    for (name, field) in &built.fields {
        let mut put = |key: String, values: &[f32]| {
            fields.insert(key, json!([floats.len(), values.len()]));
            floats.extend_from_slice(values);
        };
        if let Some(values) = &field.values {
            put(name.clone(), values);
        }
        for (material, values) in &field.weights {
            put(format!("{name}.{material}"), values);
        }
    }
    let instances: Vec<Value> = built
        .instances
        .iter()
        .map(|(name, i)| {
            json!([name, i.asset, i.origin.0 as f64 / 1e3, i.origin.1 as f64 / 1e3, i.z, i.facing as f64 / 1e3, i.scale])
        })
        .collect();
    let grid = built.grid.as_ref().map(|g| {
        json!({ "nx": g.nx, "ny": g.ny, "x": g.extent[0] as f64 / 1e3, "y": g.extent[1] as f64 / 1e3, "r": g.resolution as f64 / 1e3 })
    });
    let ok = grid.is_some() && !fields.is_empty();
    pack(json!({ "ok": ok, "grid": grid, "fields": fields, "instances": instances, "notes": notes }), &floats)
}

/// One line that changes if any field value, placed object or message changes. For comparing builds.
pub fn digest(world: &str, lib: &str) -> String {
    let bytes = run(world, lib);
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for b in &bytes {
        h = (h ^ u64::from(*b)).wrapping_mul(0x0100_0000_01b3);
    }
    format!("{} bytes {h:016x}", bytes.len())
}

/// Errors and warnings only, in the compiler's own words.
fn note(r: &via_diag::Record) -> Option<Value> {
    let severity = format!("{:?}", r.severity()).to_lowercase();
    if severity != "error" && severity != "warning" {
        return None;
    }
    let at = r.position().map(|p| [p.x_mm() as f64 / 1e3, p.y_mm() as f64 / 1e3]);
    Some(json!({ "severity": severity, "code": r.code(), "subject": r.subject(), "message": r.message(), "hint": r.hint(), "at": at }))
}

fn pack(head: Value, floats: &[f32]) -> Vec<u8> {
    let mut text = head.to_string().into_bytes();
    while text.len() % 4 != 0 {
        text.push(b' ');
    }
    let mut out = (text.len() as u32).to_le_bytes().to_vec();
    out.extend(text);
    out.extend(floats.iter().flat_map(|f| f.to_le_bytes()));
    out
}

// ---- the C-style door: the page allocates, fills, calls and frees ----

fn leak(bytes: Vec<u8>) -> *mut u8 {
    Box::into_raw(bytes.into_boxed_slice()) as *mut u8
}
unsafe fn take(p: *mut u8, n: usize) -> Vec<u8> {
    Vec::from(Box::from_raw(std::ptr::slice_from_raw_parts_mut(p, n)))
}
unsafe fn text(p: *mut u8, n: usize) -> String {
    String::from_utf8_lossy(&take(p, n)).into_owned()
}

#[no_mangle]
pub extern "C" fn via_alloc(n: usize) -> *mut u8 {
    leak(vec![0; n])
}
/// # Safety
/// `p` came from this module with length `n`.
#[no_mangle]
pub unsafe extern "C" fn via_free(p: *mut u8, n: usize) {
    drop(take(p, n));
}
/// Returns `[u32 length][bytes]`; free it with `length + 4`.
/// # Safety
/// Both buffers came from `via_alloc` with these lengths; they are freed here.
#[no_mangle]
pub unsafe extern "C" fn via_build(world: *mut u8, world_n: usize, lib: *mut u8, lib_n: usize) -> *mut u8 {
    let body = run(&text(world, world_n), &text(lib, lib_n));
    let mut out = (body.len() as u32).to_le_bytes().to_vec();
    out.extend(body);
    leak(out)
}
