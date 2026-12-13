//! The `via` binary, end to end, where the conformance runner cannot reach: it passes
//! `--diagnostics` itself (`conformance.md` 3.5) and sends no signal.

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
#[cfg(unix)]
use std::time::{Duration, Instant};

fn repo() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

/// A fresh working folder holding `world.toml`.
fn work(name: &str, world: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("via-cli-test-{}-{name}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    std::fs::write(d.join("world.toml"), world).unwrap();
    d
}

fn via(dir: &Path) -> Command {
    let mut c = Command::new(env!("CARGO_BIN_EXE_via"));
    c.current_dir(dir)
        .env("VIA_LIB", repo().join("lib"))
        .env("VIA_CONFIG_DIR", dir.join(".config"));
    c
}

const SMALL: &str = "name       = \"w\"\nextent     = [0, 0, 8, 8]\nresolution = 1\n";

/// `build.md` 14 and `diagnostics.md` 7: a `--diagnostics FILE` inside the build directory is
/// `cli.usage`, exit 2, and the directory is neither read nor written, nor its run report.
#[test]
fn diagnostics_inside_out_is_usage_and_touches_nothing() {
    for (label, out, file) in [
        ("given", Some("bx"), "bx/d.json"),
        ("dotted", Some("./sub/../bx"), "bx/d.json"),
        ("default", None, "build/w/d.json"),
    ] {
        let d = work(&format!("inside-{label}"), SMALL);
        // An existing build directory, so "untouched" means something.
        let dir = d.join(if out.is_some() { "bx" } else { "build/w" });
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join("keep.txt"), b"keep").unwrap();
        let mut c = via(&d);
        c.arg("build").arg("world.toml");
        if let Some(o) = out {
            c.args(["--out", o]);
        }
        c.args(["--diagnostics", file]);
        let o = c.output().unwrap();
        let err = String::from_utf8_lossy(&o.stderr);
        assert_eq!(o.status.code(), Some(2), "{label}: {err}");
        assert!(err.contains("cli.usage"), "{label}: {err}");
        let mut names: Vec<String> = std::fs::read_dir(&dir)
            .unwrap()
            .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
            .collect();
        names.sort();
        assert_eq!(
            names,
            ["keep.txt"],
            "{label}: the build directory was written"
        );
        let report = PathBuf::from(format!("{}.run.json", dir.display()));
        assert!(!report.exists(), "{label}: a run report was written");
        assert!(!d.join(".via").exists(), "{label}: the store was written");
        let _ = std::fs::remove_dir_all(&d);
    }
}

fn python() -> Option<String> {
    // Ask the interpreter for its native path, including on Windows under Git Bash.
    let commands = if cfg!(windows) {
        ["python", "python3"]
    } else {
        ["python3", "python"]
    };
    commands.iter().find_map(|name| {
        let output = Command::new(name)
            .args(["-c", "import sys; print(sys.executable)"])
            .output()
            .ok()?;
        let path = String::from_utf8(output.stdout).ok()?.trim().to_string();
        (output.status.success() && Path::new(&path).is_absolute()).then_some(path)
    })
}

/// `protocol.md` 6.2: Ctrl+C reaches the engine, which kills the step's tree, removes its call
/// folder and ends by the signal. The step's pid is gone afterwards.
#[cfg(unix)]
#[test]
fn ctrl_c_kills_the_step() {
    use std::os::unix::process::ExitStatusExt;
    use via_proto::probe::alive;

    let Some(py) = python() else {
        eprintln!("skipped: no python3 on PATH");
        return;
    };
    let world = format!(
        "{SMALL}\n[field.height]\nrole = \"surface\"\n\n[step.look]\nwhen    = \"lint\"\ncommand = [\"python\", \"steps/lint.py\"]\n"
    );
    let d = work("sigint", &world);
    std::fs::create_dir_all(d.join("steps")).unwrap();
    let pid_file = d.join("pid.txt");
    std::fs::write(
        d.join("steps/lint.py"),
        format!(
            "import os, time\nopen({:?}, 'w').write(str(os.getpid()))\ntime.sleep(60)\n",
            pid_file.display().to_string()
        ),
    )
    .unwrap();
    assert!(via(&d)
        .args(["config", "program", "python", &py])
        .status()
        .unwrap()
        .success());
    assert!(via(&d)
        .args(["trust", "world.toml", "--yes"])
        .stdout(Stdio::null())
        .status()
        .unwrap()
        .success());
    let mut engine = via(&d)
        .args(["build", "world.toml", "--out", "build/w"])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .unwrap();
    let start = Instant::now();
    let step_pid = loop {
        if let Ok(p) = std::fs::read_to_string(&pid_file) {
            if !p.is_empty() {
                break p.parse::<u32>().unwrap();
            }
        }
        assert!(
            start.elapsed() < Duration::from_secs(60),
            "the step never started"
        );
        std::thread::sleep(Duration::from_millis(50));
    };
    assert!(alive(step_pid));
    let pid = libc::pid_t::try_from(engine.id()).unwrap();
    // SAFETY: the child is still owned and unreaped. Signal only that process.
    let sent = unsafe { libc::kill(pid, libc::SIGINT) };
    assert_eq!(sent, 0, "SIGINT: {}", std::io::Error::last_os_error());
    let start = Instant::now();
    let status = loop {
        if let Some(s) = engine.try_wait().unwrap() {
            break s;
        }
        assert!(
            start.elapsed() < Duration::from_secs(20),
            "the engine did not end on SIGINT"
        );
        std::thread::sleep(Duration::from_millis(20));
    };
    assert_eq!(
        status.signal(),
        Some(libc::SIGINT),
        "ended by SIGINT: {status:?}"
    );
    // The kill is SIGKILL to the group; give the kernel a moment to reap.
    let start = Instant::now();
    while alive(step_pid) && start.elapsed() < Duration::from_secs(5) {
        std::thread::sleep(Duration::from_millis(20));
    }
    assert!(!alive(step_pid), "the step outlived the engine");
    let calls = d.join(".via/store/calls");
    let left: Vec<_> = std::fs::read_dir(&calls)
        .map(|r| r.flatten().map(|e| e.file_name()).collect())
        .unwrap_or_default();
    assert!(left.is_empty(), "call folders left: {left:?}");
    let _ = std::fs::remove_dir_all(&d);
}

/// `graph.md` 5.1, Memo: a plain lint's request is kept under the world's leaves, so an unchanged
/// world built into a new directory finds the lint's static key without making the build: its
/// `totals.memo_ms` is 0, where the first build's is not.
#[test]
fn an_unchanged_world_keys_a_plain_lint_from_the_memo() {
    let Some(py) = python() else {
        eprintln!("skipped: no python3 on PATH");
        return;
    };
    let world = "name       = \"w\"\nextent     = [0, 0, 1500, 1500]\nresolution = 1\n\n[field.height]\nrole = \"surface\"\nbase = 0\n\n[step.look]\nwhen    = \"lint\"\ncommand = [\"python\", \"steps/lint.py\"]\n";
    let d = work("memo", world);
    std::fs::create_dir_all(d.join("steps")).unwrap();
    std::fs::write(
        d.join("steps/lint.py"),
        "import json, os\nrequest = json.load(open(os.environ[\"VIA_STEP\"], encoding=\"utf-8\"))\nopen(os.path.join(request[\"out\"], \"diagnostics.json\"), \"w\", encoding=\"utf-8\").write(\"[]\")\n",
    )
    .unwrap();
    for args in [
        vec!["config", "program", "python", &py],
        vec!["trust", "world.toml", "--yes"],
    ] {
        assert!(via(&d)
            .args(&args)
            .stdout(Stdio::null())
            .status()
            .unwrap()
            .success());
    }
    let memo = |out: &str| -> (u64, String) {
        assert!(via(&d)
            .args(["build", "world.toml", "--out", out])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .unwrap()
            .success());
        let report = std::fs::read_to_string(d.join(format!("{out}.run.json"))).unwrap();
        let after = |key: &str| {
            report
                .split_once(key)
                .map(|(_, r)| r.split([',', '}']).next().unwrap_or("").to_string())
                .unwrap_or_default()
        };
        let look = report
            .split("\"id\":\"step:look\"")
            .nth(1)
            .and_then(|r| r.split("\"status\":\"").nth(1))
            .and_then(|r| r.split('"').next())
            .unwrap_or("")
            .to_string();
        (after("\"memo_ms\":").parse().unwrap(), look)
    };
    let (first, ran) = memo("build/a");
    assert_eq!(ran, "ran");
    let (second, reused) = memo("build/b");
    assert_eq!(reused, "reused");
    assert!(
        first > 0,
        "the first build made the whole build: {first} ms"
    );
    assert_eq!(second, 0, "the unchanged build made the whole build");
    let _ = std::fs::remove_dir_all(&d);
}
