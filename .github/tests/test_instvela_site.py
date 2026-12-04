import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SYNC = ROOT / ".github/scripts/sync-instvela-site.py"
PREPARE = ROOT / ".github/scripts/prepare-instvela-pages.py"


def git(directory, *args):
    return subprocess.check_output(["git", "-C", str(directory), *args], stderr=subprocess.PIPE, text=True).strip()


class InstvelaSiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="instvela-site-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.target = self.root / "target.git"
        self.runner = self.root / "runner"
        self.runner.mkdir()
        git(self.root, "init", "--bare", "--initial-branch=main", str(self.target))
        git(self.source, "init", "--initial-branch=main")
        git(self.source, "config", "user.name", "Test")
        git(self.source, "config", "user.email", "test@example.invalid")
        for filename in [".github/workflows/deploy-instvela-pages.yml", ".github/scripts/prepare-instvela-pages.py", ".github/CODEOWNERS"]:
            destination = self.source / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / filename, destination)
        self.write("index.html", "Homepage, not the instrument")
        self.write("kgstudio/index.html", "Studio, not the instrument")
        self.write("instvela/index.html", '<script src="/instvela/assets/app.js"></script>')
        self.write("instvela/assets/app.js", 'new URL("/instvela/config.json", location.href)')
        self.write("instvela/config.json", '{"models": []}')
        self.write("instvela/obsolete.mid", "old example")
        binary = self.source / "instvela/runtime.wasm"
        binary.write_bytes(b"\0asm\xff/instvela/")
        self.commit("Initial publication")

    def write(self, path, content):
        file = self.source / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)

    def commit(self, message):
        git(self.source, "add", "--all")
        git(self.source, "commit", "-m", message)

    def sync(self, expected=0, token="test-token"):
        result = subprocess.run(
            ["python3", str(SYNC)], cwd=self.source, capture_output=True, text=True,
            env={**os.environ, "SYNC_TOKEN": token, "TARGET_REPOSITORY_URL": str(self.target), "RUNNER_TEMP": str(self.runner)},
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn("test-token", result.stdout + result.stderr)
        self.assertEqual(list(self.runner.iterdir()), [])
        return result

    def test_initial_export_and_homepage_only_update(self):
        self.sync()
        first = git(self.target, "rev-parse", "main")
        self.assertEqual(git(self.target, "show", "main:index.html"), (self.source / "instvela/index.html").read_text())
        paths = git(self.target, "ls-tree", "-r", "--name-only", "main").splitlines()
        self.assertNotIn("kgstudio/index.html", paths)
        self.assertNotIn(".github/workflows/sync-instvela-site.yml", paths)
        self.assertIn(".github/workflows/deploy-instvela-pages.yml", paths)
        self.sync()
        self.write("index.html", "Changed homepage")
        self.commit("Homepage-only update")
        self.sync()
        self.assertEqual(git(self.target, "rev-parse", "main"), first)

    def test_asset_updates_deletions_and_older_publication(self):
        first_source = git(self.source, "rev-parse", "HEAD")
        self.sync()
        (self.source / "instvela/obsolete.mid").unlink()
        self.write("instvela/new.mid", "new example")
        self.commit("Update instrument")
        self.sync()
        latest = git(self.target, "rev-parse", "main")
        paths = git(self.target, "ls-tree", "-r", "--name-only", "main").splitlines()
        self.assertIn("instvela/new.mid", paths)
        self.assertNotIn("instvela/obsolete.mid", paths)
        marker = json.loads(git(self.target, "show", "main:.instvela-source.json"))
        self.assertEqual(marker["commit"], git(self.source, "rev-parse", "HEAD"))
        git(self.source, "checkout", "--detach", first_source)
        self.assertIn("older publication", self.sync().stdout)
        self.assertEqual(git(self.target, "rev-parse", "main"), latest)

    def test_manual_destination_changes_are_preserved(self):
        self.sync()
        checkout = self.root / "manual"
        git(self.root, "clone", str(self.target), str(checkout))
        git(checkout, "config", "user.name", "Test")
        git(checkout, "config", "user.email", "test@example.invalid")
        (checkout / "manual.txt").write_text("Keep this change")
        git(checkout, "add", ".")
        git(checkout, "commit", "-m", "Manual change")
        git(checkout, "push", "origin", "main")
        before = git(self.target, "rev-parse", "main")
        self.assertIn("manual commit", self.sync(expected=1).stderr)
        self.assertEqual(git(self.target, "rev-parse", "main"), before)

    def test_missing_token(self):
        self.assertIn("INSTVELA_PAGES_SYNC_TOKEN", self.sync(expected=1, token="").stderr)

    def test_custom_domain_and_project_preview_packaging(self):
        original = (self.source / "instvela/assets/app.js").read_bytes()
        for base, name in [("", "domain"), ("/instvela-site", "preview")]:
            output = self.root / name
            subprocess.run(["python3", str(PREPARE), "--source", str(self.source), "--output", str(output), "--base-path", base], check=True)
            self.assertIn(f'{base}/instvela/assets/app.js', (output / "index.html").read_text())
            self.assertIn(f'{base}/instvela/config.json', (output / "instvela/assets/app.js").read_text())
            self.assertEqual((output / "instvela/runtime.wasm").read_bytes(), (self.source / "instvela/runtime.wasm").read_bytes())
            self.assertFalse((output / ".github").exists())
            self.assertFalse((output / "kgstudio").exists())
        self.assertEqual((self.source / "instvela/assets/app.js").read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
