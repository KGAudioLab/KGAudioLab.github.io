#!/usr/bin/env python3
"""Package the existing compiled app at the site root and its asset prefix."""

import argparse
from pathlib import Path
import re
import shutil


def prepare_site(source: Path, output: Path, base_path: str = "") -> None:
    base_path = base_path.rstrip("/")
    if base_path and (
        not re.fullmatch(r"(?:/[A-Za-z0-9._~-]+)+", base_path)
        or any(part in {".", ".."} for part in base_path.split("/"))
    ):
        raise ValueError("Invalid Pages base path")
    app = source / "instvela"
    if not (app / "index.html").is_file():
        raise ValueError("Missing compiled instvela/index.html")
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(app, output / "instvela")
    shutil.copyfile(app / "index.html", output / "index.html")

    # The custom domain has an empty base path. Also support the project-site
    # preview URL, e.g. /instvela-site/, without changing the committed build.
    if base_path:
        for path in output.rglob("*"):
            if path.suffix in {".html", ".js", ".mjs", ".css"}:
                content = path.read_bytes()
                updated = content.replace(b"/instvela/", (base_path + "/instvela/").encode())
                if content != updated:
                    path.write_bytes(updated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-path", default="")
    args = parser.parse_args()
    prepare_site(args.source, args.output, args.base_path)
