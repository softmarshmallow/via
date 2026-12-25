"""Exercise the shell entry point with disposable source, build and project directories."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


def write(path, contents, *, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)
    if executable:
        path.chmod(0o755)


def snapshot(root):
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()
    }


@unittest.skipIf(os.name != "posix", "install.sh targets macOS and Linux")
class InstallTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.base = Path(work.name).resolve()
        self.src = self.base / "source"
        self.prefix = self.base / "Via $HOME's tools"
        self.game = self.base / "game"
        self.loader = self.game / "addons/via_loader"
        self.python = self.base / "fake-python"
        self.env = dict(os.environ, HOME=str(self.base), PATH=f"{self.base}:{os.environ['PATH']}",
                        VIA_CONFIG_DIR=str(self.base / "other"), CARGO_TARGET_DIR="target")
        write(self.python, "#!/bin/sh\nexit 0\n", executable=True)
        write(self.game / "project.godot", "")
        for file in ["install.sh", "tools/install/installer.py"]:
            (self.src / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / file, self.src / file)
        for file in ["LICENSE", "ASSETS.md", "tools/caverns/author.py", "tools/packgen/packgen.py",
                     "lib/land/caverns/plan.py", "lib/land/caverns/__init__.py",
                     "lib/land/kinds.toml", "engines/gltf/export.py", "engines/usd/export.py",
                     "engines/godot/project.godot"]:
            write(self.src / file, "fixture")
        self.original = self.src / "engines/godot/addons/via_loader"
        write(self.original / "plugin.cfg", 'name="via loader"\n')
        write(self.original / "loader.gd", "first")
        write(self.base / "cargo", """#!/bin/sh
set -eu
mkdir -p target/release
cat > target/release/via <<'END'
#!/bin/sh
set -eu
case "$1" in
  config)
    test -e "$4"
    printf '%s\\n' "$4" > "$VIA_CONFIG_DIR/$3"
    test -z "${FAIL_CONFIG:-}"
    ;;
  --version) echo via-test ;;
esac
END
chmod +x target/release/via
cp target/release/via target/release/via-terrain
""", executable=True)

    def invoke(self, *args, success=True):
        result = subprocess.run([self.src / "install.sh", *args], cwd=self.base,
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def install(self, *, prefix=None, godot=None, python=None, success=True):
        self.invoke("--prefix", prefix or self.prefix, "--godot", godot or self.game,
                    "--python", python or self.python, success=success)

    def test_update_and_uninstall(self):
        self.install()
        for path in ["LICENSE", "ASSETS.md", "lib/land/kinds.toml", "tools/caverns/author.py",
                     "engines/gltf/export.py", "engines/usd/export.py"]:
            self.assertEqual((self.prefix / path).read_text(), "fixture")
        self.assertFalse((self.base / "other").exists())
        write(self.prefix / "config/trust.toml", "held = true")
        write(self.original / "loader.gd", "second")
        self.install()
        self.assertEqual((self.loader / "loader.gd").read_text(), "second")
        self.assertEqual((self.prefix / "config/trust.toml").read_text(), "held = true")
        self.assertEqual(subprocess.check_output([self.prefix / "bin/via", "--version"],
                                                 text=True).strip(), "via-test")
        self.invoke("--uninstall", "--prefix", self.prefix)
        self.assertFalse(self.prefix.exists())
        self.assertTrue(self.loader.exists())
        self.assertTrue(self.python.exists())

    def test_preserves_editor_uids(self):
        self.install()
        write(self.loader / "loader.gd.uid", "uid://editor")
        write(self.original / "loader.gd", "second")
        self.install()
        self.assertEqual((self.loader / "loader.gd.uid").read_text(), "uid://editor")
        self.assertEqual((self.loader / "loader.gd").read_text(), "second")

    def test_incomplete_source_copy_leaves_existing_install_untouched(self):
        self.install()
        before = snapshot(self.prefix), snapshot(self.loader)
        (self.src / "tools/caverns/author.py").unlink()
        self.install(success=False)
        self.assertEqual(before, (snapshot(self.prefix), snapshot(self.loader)))

    def test_overlaps_and_aliases(self):
        before = snapshot(self.original)
        self.install(godot=self.src / "engines/godot", success=False)
        self.assertEqual(snapshot(self.original), before)
        link = self.base / "alias"
        link.symlink_to(self.src / "engines/godot")
        self.install(godot=link, success=False)
        self.install(prefix=self.loader / "nested", success=False)
        self.install(prefix=self.src / "lib/nested", success=False)
        (self.game / "addons").symlink_to(self.original.parent)
        self.install(success=False)
        self.assertEqual(snapshot(self.original), before)
        self.assertFalse(self.prefix.exists())

    def test_failures_leave_both_destinations_unchanged(self):
        self.install()
        before = snapshot(self.prefix), snapshot(self.loader)
        self.install(python=self.base / "missing", success=False)
        self.assertEqual(before, (snapshot(self.prefix), snapshot(self.loader)))
        write(self.original / "loader.gd", "incoming")
        self.env["FAIL_CONFIG"] = "1"
        self.install(success=False)
        self.assertEqual(before, (snapshot(self.prefix), snapshot(self.loader)))

    def test_edited_content_is_protected(self):
        self.install()
        write(self.loader / "loader.gd", "user code")
        before = snapshot(self.prefix), snapshot(self.loader)
        self.install(success=False)
        self.assertEqual(before, (snapshot(self.prefix), snapshot(self.loader)))
        write(self.prefix / "lib/local.py", "user code")
        self.invoke("--uninstall", "--prefix", self.prefix, success=False)
        self.assertEqual((self.prefix / "lib/local.py").read_text(), "user code")

    def test_unmanaged_plugin_or_earlier_install(self):
        write(self.loader / "plugin.cfg", 'name="via loader"\n')
        self.install(success=False)
        self.assertFalse(self.prefix.exists())
        write(self.prefix / ".via-install", "via install; made by /old/install.sh\n")
        self.invoke("--uninstall", "--prefix", self.prefix, success=False)
        self.assertTrue((self.prefix / ".via-install").exists())

    def test_archive_and_git_payloads_match(self):
        self.install()
        before = snapshot(self.prefix / "lib")
        subprocess.run(["git", "init", "-q"], cwd=self.src, check=True)
        subprocess.run(["git", "add", "lib", "engines"], cwd=self.src, check=True)
        write(self.src / "lib/scratch.py", "private additions stay out")
        self.install()
        self.assertEqual(before, snapshot(self.prefix / "lib"))
