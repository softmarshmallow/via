//! Which program runs a step (`spec/protocol.md` 6.1 and 6.3).
//!
//! A bare name such as `python` means the user's configured program or the matching distribution's
//! default. The engine never searches `PATH` or a world's folder.

use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::LazyLock;

const WHEEL_PYTHON: &str = "VIA_WHEEL_PYTHON";

struct Distribution {
    root: PathBuf,
    wheel: bool,
    python: Option<PathBuf>,
}

static DISTRIBUTION: LazyLock<Option<Distribution>> = LazyLock::new(|| {
    let exe = std::env::current_exe().ok()?.canonicalize().ok()?;
    distribution(&exe, std::env::var_os(WHEEL_PYTHON).map(PathBuf::from))
});

fn distribution(exe: &Path, wheel_python: Option<PathBuf>) -> Option<Distribution> {
    if !exe.is_absolute()
        || !exe.ends_with(if cfg!(windows) {
            "bin/via.exe"
        } else {
            "bin/via"
        })
    {
        return None;
    }
    let root = exe.parent()?.parent()?;
    let bytes = std::fs::read(root.join("via-distribution.json")).ok()?;
    let marker: serde_json::Value = serde_json::from_slice(&bytes).ok()?;
    if marker["format"] != "via-distribution-1" || marker["version"] != env!("CARGO_PKG_VERSION") {
        return None;
    }
    let wheel = marker["runtime"] == "wheel";
    let python = if wheel {
        // The wheel launcher passes its own interpreter. Keep the venv path even if it is a symlink.
        wheel_python.filter(|p| p.is_absolute())
    } else {
        Some(root.join(if cfg!(windows) {
            "runtime/python/python.exe"
        } else {
            "runtime/python/bin/python3.12"
        }))
    };
    Some(Distribution {
        root: root.to_path_buf(),
        wheel,
        python,
    })
}

fn shipped(dist: &Distribution, name: &str) -> Option<PathBuf> {
    let path = match name {
        "python" => dist.python.clone()?,
        "via-terrain" if cfg!(windows) => dist.root.join("bin/via-terrain.exe"),
        "via-terrain" => dist.root.join("bin/via-terrain"),
        _ => return None,
    };
    path.is_file().then_some(path)
}

/// The same Python environment for plain commands and workers (6.1, 8.1).
pub fn python_env(cmd: &mut Command, sdk: Option<&Path>) {
    python_env_at(cmd, sdk, DISTRIBUTION.as_ref());
}

fn python_env_at(cmd: &mut Command, sdk: Option<&Path>, dist: Option<&Distribution>) {
    cmd.env("PYTHONHASHSEED", "0")
        .env("PYTHONDONTWRITEBYTECODE", "1")
        .env("PYTHONSAFEPATH", "1")
        .env("PYTHONUTF8", "1");
    if dist.is_some_and(|d| d.wheel) {
        cmd.env_remove(WHEEL_PYTHON);
    }
    if let Some(install) =
        dist.filter(|d| shipped(d, "python").as_deref() == Some(Path::new(cmd.get_program())))
    {
        cmd.env_remove("PYTHONHOME").env_remove("PYTHONPATH");
        // The portable runtime owns NumPy. A wheel may use a user-site installation.
        if !install.wheel {
            cmd.env("PYTHONNOUSERSITE", "1");
        }
        if let Some(sdk) = sdk {
            cmd.env("PYTHONPATH", sdk);
        }
    } else if let Some(sdk) = sdk {
        let mut paths = vec![sdk.to_path_buf()];
        if let Some(old) = std::env::var_os("PYTHONPATH") {
            paths.extend(std::env::split_paths(&old));
        }
        if let Ok(joined) = std::env::join_paths(paths) {
            cmd.env("PYTHONPATH", joined);
        }
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum ProgramError {
    /// No `[program.<name>]` in `config.toml`: `protocol.no_program`, hint
    /// `via config program <name> <path>`.
    NotConfigured { name: String, config: PathBuf },
    /// `config.toml` exists but does not parse, or `path` is not an absolute string.
    BadConfig { config: PathBuf, reason: String },
}

impl std::fmt::Display for ProgramError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            ProgramError::NotConfigured { name, config } => write!(
                f,
                "no program named {name} in {}; run `via config program {name} <path>`",
                config.display()
            ),
            ProgramError::BadConfig { config, reason } => {
                write!(f, "{}: {reason}", config.display())
            }
        }
    }
}

/// The user config folder: `VIA_CONFIG_DIR` if set, else the system's place for it.
pub fn config_dir() -> Option<PathBuf> {
    if let Some(d) = std::env::var_os("VIA_CONFIG_DIR") {
        return Some(PathBuf::from(d));
    }
    if cfg!(windows) {
        return std::env::var_os("APPDATA").map(|a| PathBuf::from(a).join("via"));
    }
    let home = std::env::var_os("HOME").map(PathBuf::from);
    if cfg!(target_os = "macos") {
        return home.map(|h| h.join("Library/Application Support/via"));
    }
    match std::env::var_os("XDG_CONFIG_HOME") {
        Some(x) if !x.is_empty() => Some(PathBuf::from(x).join("via")),
        _ => home.map(|h| h.join(".config/via")),
    }
}

/// Resolves a program name through config first, then the two fixed distribution defaults.
pub fn resolve(name: &str, config_dir: &Path) -> Result<PathBuf, ProgramError> {
    resolve_at(name, config_dir, DISTRIBUTION.as_ref())
}

fn resolve_at(
    name: &str,
    config_dir: &Path,
    dist: Option<&Distribution>,
) -> Result<PathBuf, ProgramError> {
    match configured(name, config_dir) {
        Err(e @ ProgramError::NotConfigured { .. }) => dist.and_then(|d| shipped(d, name)).ok_or(e),
        other => other,
    }
}

fn configured(name: &str, config_dir: &Path) -> Result<PathBuf, ProgramError> {
    let config = config_dir.join("config.toml");
    let not_configured = || ProgramError::NotConfigured {
        name: name.to_owned(),
        config: config.clone(),
    };
    let text = match std::fs::read_to_string(&config) {
        Ok(t) => t,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound && !config.is_symlink() => {
            return Err(not_configured())
        }
        Err(e) => {
            return Err(ProgramError::BadConfig {
                config,
                reason: e.to_string(),
            })
        }
    };
    let table: toml::Table =
        text.parse()
            .map_err(|e: toml::de::Error| ProgramError::BadConfig {
                config: config.clone(),
                reason: e.to_string(),
            })?;
    let programs = table.get("program").ok_or_else(not_configured)?;
    let programs = programs.as_table().ok_or_else(|| ProgramError::BadConfig {
        config: config.clone(),
        reason: "`program` must be a table".into(),
    })?;
    let entry = programs.get(name).ok_or_else(not_configured)?;
    let path =
        entry
            .get("path")
            .and_then(|p| p.as_str())
            .ok_or_else(|| ProgramError::BadConfig {
                config: config.clone(),
                reason: format!("[program.{name}] has no string `path`"),
            })?;
    let path = PathBuf::from(path);
    if !path.is_absolute() {
        return Err(ProgramError::BadConfig {
            config,
            reason: format!("[program.{name}] path {} is not absolute", path.display()),
        });
    }
    Ok(path)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shipped_programs_require_a_matching_install_and_an_absent_entry() {
        let install = tempfile::tempdir().unwrap();
        let root = install.path();
        let exe = root
            .join("bin")
            .join(format!("via{}", std::env::consts::EXE_SUFFIX));
        let python = root.join(if cfg!(windows) {
            "runtime/python/python.exe"
        } else {
            "runtime/python/bin/python3.12"
        });
        let native = exe.with_file_name(format!("via-terrain{}", std::env::consts::EXE_SUFFIX));
        std::fs::create_dir(exe.parent().unwrap()).unwrap();
        std::fs::create_dir_all(python.parent().unwrap()).unwrap();
        std::fs::write(&exe, "").unwrap();
        std::fs::write(&python, "").unwrap();
        std::fs::write(&native, "").unwrap();
        let marker = root.join("via-distribution.json");
        let config = root.join("config.toml");
        let resolve = |name| {
            let dist = distribution(&exe, Some(native.clone()));
            resolve_at(name, root, dist.as_ref())
        };
        assert!(resolve("python").is_err());
        for bad in ["{", r#"{"format":"via-distribution-1","version":"other"}"#] {
            std::fs::write(&marker, bad).unwrap();
            assert!(resolve("python").is_err());
        }
        let value = serde_json::json!({
            "format": "via-distribution-1", "version": env!("CARGO_PKG_VERSION")
        });
        std::fs::write(&marker, value.to_string()).unwrap();
        assert_eq!(resolve("python").unwrap(), python);
        assert_eq!(resolve("via-terrain").unwrap(), native);
        assert!(resolve("other").is_err());
        for bad in [
            "[",
            "program = 42",
            "[program.python]",
            "[program.python]\npath = 'relative'",
        ] {
            std::fs::write(&config, bad).unwrap();
            assert!(matches!(
                resolve("python"),
                Err(ProgramError::BadConfig { .. })
            ));
        }
        let override_path = root.join("missing");
        std::fs::write(
            &config,
            format!("[program.python]\npath = '{}'", override_path.display()),
        )
        .unwrap();
        assert_eq!(resolve("python").unwrap(), override_path);
        assert_eq!(resolve("via-terrain").unwrap(), native);
        std::fs::remove_file(&native).unwrap();
        assert!(resolve("via-terrain").is_err());
    }

    #[test]
    fn wheel_python_is_a_default_only_for_the_matching_wheel() {
        let install = tempfile::tempdir().unwrap();
        let root = install.path();
        let bin = root.join("bin");
        std::fs::create_dir(&bin).unwrap();
        let exe = bin.join(format!("via{}", std::env::consts::EXE_SUFFIX));
        let terrain = bin.join(format!("via-terrain{}", std::env::consts::EXE_SUFFIX));
        let python = root.join("venv python");
        std::fs::write(&terrain, "").unwrap();
        std::fs::write(&python, "").unwrap();
        let marker = root.join("via-distribution.json");
        let write_marker = |version: &str| {
            let value = serde_json::json!({
                "format": "via-distribution-1", "version": version, "runtime": "wheel"
            });
            std::fs::write(&marker, value.to_string()).unwrap();
        };
        write_marker("wrong");
        assert!(distribution(&exe, Some(python.clone())).is_none());
        write_marker(env!("CARGO_PKG_VERSION"));
        for path in [
            None,
            Some(PathBuf::from("relative")),
            Some(root.join("missing")),
        ] {
            let dist = distribution(&exe, path).unwrap();
            assert!(resolve_at("python", root, Some(&dist)).is_err());
            assert_eq!(
                resolve_at("via-terrain", root, Some(&dist)).unwrap(),
                terrain
            );
        }
        let wheel = distribution(&exe, Some(python.clone())).unwrap();
        let resolve = || resolve_at("python", root, Some(&wheel));
        assert_eq!(resolve().unwrap(), python);
        let config = root.join("config.toml");
        std::fs::write(&config, "[program.python]").unwrap();
        assert!(matches!(resolve(), Err(ProgramError::BadConfig { .. })));
        let custom = root.join("custom");
        std::fs::write(
            &config,
            format!("[program.python]\npath = '{}'", custom.display()),
        )
        .unwrap();
        assert_eq!(resolve().unwrap(), custom);

        let sdk = root.join("sdk");
        let mut cmd = Command::new(&python);
        python_env_at(&mut cmd, Some(&sdk), Some(&wheel));
        let env: std::collections::BTreeMap<_, _> = cmd.get_envs().collect();
        let key = std::ffi::OsStr::new;
        assert_eq!(env[key("PYTHONPATH")], Some(sdk.as_os_str()));
        assert_eq!(env[key("PYTHONHOME")], None);
        assert_eq!(env[key(WHEEL_PYTHON)], None);
        assert!(!env.contains_key(key("PYTHONNOUSERSITE")));
    }

    #[test]
    fn resolves_only_what_config_names() {
        let dir = tempfile::tempdir().unwrap();
        assert!(matches!(
            resolve("python", dir.path()),
            Err(ProgramError::NotConfigured { .. })
        ));
        // Absolute on this system: a drive on Windows, where `/opt/...` is not absolute. Written
        // as a TOML literal string, so the backslashes need no escaping.
        let abs = if cfg!(windows) {
            r"C:\py\python.exe"
        } else {
            "/opt/py/bin/python3"
        };
        std::fs::write(
            dir.path().join("config.toml"),
            format!("[program.python]\npath = '{abs}'\n[program.rel]\npath = 'py'\n"),
        )
        .unwrap();
        assert_eq!(resolve("python", dir.path()).unwrap(), PathBuf::from(abs));
        assert!(matches!(
            resolve("python3", dir.path()),
            Err(ProgramError::NotConfigured { .. })
        ));
        assert!(matches!(
            resolve("rel", dir.path()),
            Err(ProgramError::BadConfig { .. })
        ));
    }
}
