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

#[test]
fn absolute_command_arguments_are_rejected_on_every_host() {
    for path in [
        "/tmp/lint.py",
        r"\tmp\lint.py",
        r"\\server\share\lint.py",
        r"C:\steps\lint.py",
        "d:/steps/lint.py",
    ] {
        // Finding the code folder at the script must not end argument validation.
        let world = format!(
            "{SMALL}\n[field.height]\nrole = 'surface'\n[step.look]\nwhen = 'lint'\n\
             command = ['python', 'steps/lint.py', '{path}']\n"
        );
        let dir = work("absolute-command", &world);
        std::fs::create_dir(dir.join("steps")).unwrap();
        std::fs::write(dir.join("steps/lint.py"), "").unwrap();
        let output = via(&dir).args(["build", "world.toml"]).output().unwrap();
        let err = String::from_utf8_lossy(&output.stderr);
        assert_eq!(output.status.code(), Some(1), "{path}: {err}");
        assert!(err.contains("protocol.absolute_path"), "{path}: {err}");
        let _ = std::fs::remove_dir_all(dir);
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

/// A portable installation locates both programs without config and runs the carried SDK
/// through both transports with site packages disabled (-S). The one-word program's file keys
/// its result (graph.md 5.1).
#[cfg(unix)]
#[test]
fn portable_programs_follow_the_binary() {
    use std::fs;
    use std::os::unix::fs::{symlink, PermissionsExt};

    let Some(py) = python() else {
        eprintln!("skipped: no python3 on PATH");
        return;
    };
    let world = format!(
        r#"{SMALL}
[field.height]
role = "surface"

[step.plain]
when = "lint"
command = ["python", "-S", "-m", "viasdk", "steps/check.py"]

[step.worker]
when = "lint"
worker = true
command = ["python", "-S", "-m", "viasdk", "steps/check.py"]

[step.native]
when = "lint"
command = ["via-terrain"]
"#
    );
    let d = work("portable", &world);
    fs::create_dir(d.join("steps")).unwrap();
    fs::write(
        d.join("steps/check.py"),
        r#"import importlib.util, os, sys, via, viasdk
from pathlib import Path

def lint(step):
    assert sys.flags.no_user_site and "PYTHONHOME" not in os.environ
    sdk = Path(os.environ["PYTHONPATH"])
    assert sdk.parent.name == "sdk" and Path(viasdk.__file__).parent.parent == sdk
    assert Path(via.__file__).parent.parent == sdk
    assert via.PROTOCOL == os.environ["VIA_PROTOCOL"] == "via-step-1"
    assert via.__all__ == viasdk.__all__
    assert all(getattr(via, name) is getattr(viasdk, name) for name in via.__all__)
    assert isinstance(step, via.Step)
    # Craft is offline authoring on the host (craft.md 5).
    assert importlib.util.find_spec("via.craft") is None
    Path("plain" if os.getenv("VIA_STEP") else "worker").touch()
"#,
    )
    .unwrap();
    let root = d.join("install");
    fs::create_dir_all(root.join("bin")).unwrap();
    fs::copy(env!("CARGO_BIN_EXE_via"), root.join("bin/via")).unwrap();
    fs::create_dir_all(root.join("runtime/python/bin")).unwrap();
    symlink(py, root.join("runtime/python/bin/python3.12")).unwrap();
    let native = root.join("bin/via-terrain");
    fs::write(&native, "#!/bin/sh\necho first >> runs\n").unwrap();
    fs::set_permissions(&native, fs::Permissions::from_mode(0o755)).unwrap();
    let marker = serde_json::json!({
        "format": "via-distribution-1", "version": env!("CARGO_PKG_VERSION")
    });
    fs::write(root.join("via-distribution.json"), marker.to_string()).unwrap();
    let run = |install: &Path, args: &[&str]| {
        let o = Command::new(install.join("bin/via"))
            .current_dir(&d)
            .env("VIA_CONFIG_DIR", d.join(".config"))
            .env("PYTHONHOME", d.join("absent"))
            .env("PYTHONPATH", &d)
            .env("PATH", "")
            .args(args)
            .output()
            .unwrap();
        assert!(o.status.success(), "{o:?}");
    };
    let build = ["build", "world.toml"];
    run(&root, &build);
    assert!(!d.join("runs").exists() && !d.join("worker").exists() && !d.join("plain").exists());
    run(&root, &["trust", "world.toml", "--yes"]);
    run(&root, &build);
    assert_eq!(fs::read_to_string(d.join("runs")).unwrap(), "first\n");
    let moved = d.join("moved install");
    fs::rename(root, &moved).unwrap();
    for name in ["plain", "worker"] {
        fs::remove_file(d.join(name)).unwrap();
    }
    fs::write(
        moved.join("bin/via-terrain"),
        "#!/bin/sh\necho second >> runs\n",
    )
    .unwrap();
    run(&moved, &build);
    assert_eq!(
        fs::read_to_string(d.join("runs")).unwrap(),
        "first\nsecond\n"
    );
    run(
        &moved,
        &[
            "build",
            "world.toml",
            "--rerun-step",
            "plain",
            "--rerun-step",
            "worker",
        ],
    );
    assert_eq!(
        fs::read_to_string(d.join("runs")).unwrap(),
        "first\nsecond\n"
    );
    assert!(d.join("worker").is_file() && d.join("plain").is_file());
    assert!(!d.join(".config/config.toml").exists());
    fs::remove_dir_all(&d).unwrap();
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
