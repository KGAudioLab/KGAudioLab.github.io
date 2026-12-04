#!/usr/bin/env python3
"""Export a published homepage's InstVELA files to its standalone repository."""

import filecmp
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

SOURCE_REPOSITORY = "valkgardr/valkgardr.github.io"
MARKER = ".instvela-source.json"
EXPORT_PATHS = [
    "instvela",
    ".github/workflows/deploy-instvela-pages.yml",
    ".github/scripts/prepare-instvela-pages.py",
    ".github/CODEOWNERS",
]
README = """# InstVELA

This repository is generated from the compiled `instvela/` app in
[Valkgardr Audio Lab](https://github.com/valkgardr/valkgardr.github.io).
Its source publication is recorded in `.instvela-source.json`.

The root `index.html` displays the app while `instvela/` preserves the build's
asset, worker, configuration, and WebAssembly paths. The Pages workflow also
supports the project preview URL before a custom domain is configured.

Set **Settings → Pages → Source** to **GitHub Actions**. Manage `instvela.com`
through Pages settings; no `CNAME` file is required.
After setting or changing the custom domain, run **Deploy InstVELA Pages** again
so the packaged asset URLs match the new site's base path.

Make app and deployment changes in the upstream source repository. Direct
commits here stop automatic synchronization so they cannot be overwritten.
"""


def git(directory: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(directory), *args], check=check, stdout=subprocess.PIPE
    )


def export_site(source: Path, output: Path) -> None:
    archive = git(source, "archive", "--format=tar", "HEAD", *EXPORT_PATHS).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            relative = Path(member.name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Invalid export path")
            target = output / relative
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tar.extractfile(member).read())
            else:
                raise ValueError("Links are not supported in the static export")
    shutil.copyfile(output / "instvela/index.html", output / "index.html")
    (output / "README.md").write_text(README)


def sync(source: Path, target_url: str, runner_temp: Path) -> None:
    if not os.environ.get("SYNC_TOKEN"):
        raise ValueError("Missing environment secret: INSTVELA_PAGES_SYNC_TOKEN")
    source_sha = git(source, "rev-parse", "HEAD").stdout.decode().strip()
    with tempfile.TemporaryDirectory(prefix="instvela-sync-", dir=runner_temp) as folder:
        workspace = Path(folder)
        helper = workspace / "askpass"
        helper.write_text("""#!/usr/bin/env bash
case "$1" in
  *Username*) printf '%s\\n' 'x-access-token' ;;
  *Password*) printf '%s\\n' "$SYNC_TOKEN" ;;
  *) exit 1 ;;
esac
""")
        helper.chmod(0o700)
        os.environ.update(GIT_ASKPASS=str(helper), GIT_TERMINAL_PROMPT="0")
        target = workspace / "target"
        git(workspace, "init", "--initial-branch=main", str(target))
        git(target, "remote", "add", "origin", target_url)
        refs = git(target, "ls-remote", "origin").stdout.decode()
        if refs:
            if not any(line.endswith("\trefs/heads/main") for line in refs.splitlines()):
                raise ValueError("Destination is nonempty but has no main branch")
            git(target, "fetch", "--depth=1", "origin", "refs/heads/main")
            git(target, "checkout", "-B", "main", "FETCH_HEAD")
            marker = target / MARKER
            if not marker.is_file():
                raise ValueError("Destination is not an InstVELA export; refusing to overwrite it")
            previous = json.loads(marker.read_text())
            previous_sha = previous.get("commit", "")
            if previous.get("repository") != SOURCE_REPOSITORY or not re.fullmatch(r"[0-9a-f]{40}", previous_sha):
                raise ValueError("Invalid source provenance in the destination")
            subject = git(target, "log", "-1", "--format=%s").stdout.decode().strip()
            if subject != f"Sync InstVELA from {previous_sha}":
                raise ValueError("Destination has a manual commit; reconcile it before syncing")
            if git(source, "merge-base", "--is-ancestor", previous_sha, source_sha, check=False).returncode:
                if git(source, "merge-base", "--is-ancestor", source_sha, previous_sha, check=False).returncode == 0:
                    print("Skipping an older publication; the destination is newer.")
                    return
                raise ValueError("Cannot verify source ancestry; refusing to overwrite the destination")

        exported = workspace / "export"
        exported.mkdir()
        export_site(source, exported)
        files = {p.relative_to(exported).as_posix() for p in exported.rglob("*") if p.is_file()}
        tracked = set(filter(None, git(target, "ls-files", "-z").stdout.decode().split("\0"))) - {MARKER}
        if files == tracked and all(filecmp.cmp(exported / p, target / p, shallow=False) for p in files):
            print("InstVELA is unchanged; no commit or deployment is needed.")
            return
        for path in target.iterdir():
            if path.name != ".git":
                if path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
                else:
                    path.unlink()
        shutil.copytree(exported, target, dirs_exist_ok=True)
        (target / MARKER).write_text(json.dumps({"repository": SOURCE_REPOSITORY, "commit": source_sha}, indent=2) + "\n")
        git(target, "config", "user.name", "github-actions[bot]")
        git(target, "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
        git(target, "add", "--all")
        git(target, "commit", "-m", f"Sync InstVELA from {source_sha}")
        # No force push: a concurrent destination update must be preserved.
        git(target, "push", "origin", "HEAD:refs/heads/main")
        print(f"Published InstVELA from {source_sha}.")


if __name__ == "__main__":
    try:
        sync(Path.cwd(), os.environ["TARGET_REPOSITORY_URL"], Path(os.environ["RUNNER_TEMP"]))
    except (ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f"::error::{error}", file=sys.stderr)
        sys.exit(1)
