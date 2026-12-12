#!/usr/bin/env python3
"""Build a static, in-browser version of the app with stlite.

Copies app.py and the src/ package into dist/ and writes dist/index.html, which
loads stlite (Streamlit compiled to WebAssembly via Pyodide) and runs the app
entirely in the visitor's browser. The output is plain static files, ready for
Cloudflare Pages or any static host.

Usage:
    python scripts/build_web.py [--out dist] [--stlite-url URL] [--pyodide-url URL]

Standard library only, so it runs in any build image without installing anything.
"""

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STLITE_VERSION = "1.14.0"
STLITE_CDN = f"https://cdn.jsdelivr.net/npm/@stlite/browser@{STLITE_VERSION}/build"

# Entrypoint for the browser. stlite allows top-level await, which lets the app
# pause during simulations so progress bars can draw. (Plain Python doesn't allow
# it, so this file is generated rather than kept in the repository.)
WEB_ENTRYPOINT = "web_main.py"
WEB_ENTRYPOINT_SOURCE = "import app\n\nawait app.main()\n"

# Python files the app needs at runtime, relative to the repository root
APP_FILES = ["app.py", *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "src").rglob("*.py"))]

INDEX_TEMPLATE = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no" />
    <title>Domino Simulation</title>
    <meta name="description" content="Two-player domino strategy simulator with Monte Carlo comparison, running in your browser." />
    <link rel="stylesheet" href="__STLITE_URL__/stlite.css" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module">
      import { mount } from "__STLITE_URL__/stlite.js";
      mount(__MOUNT_OPTIONS__, document.getElementById("root"));
    </script>
  </body>
</html>
"""


def build(out: Path, stlite_url: str, pyodide_url: str | None) -> None:
    if out.exists():
        shutil.rmtree(out)
    app_dir = out / "app"

    files = {}
    for rel in APP_FILES:
        dest = app_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest)
        files[rel] = {"url": f"./app/{rel}"}
    files[WEB_ENTRYPOINT] = WEB_ENTRYPOINT_SOURCE

    options = {
        "entrypoint": WEB_ENTRYPOINT,
        "files": files,
        "requirements": [],
        "streamlitConfig": {
            "client.toolbarMode": "viewer",
            "browser.gatherUsageStats": False,
        },
    }
    if pyodide_url:
        options["pyodideUrl"] = pyodide_url

    html = INDEX_TEMPLATE.replace("__STLITE_URL__", stlite_url.rstrip("/")).replace(
        "__MOUNT_OPTIONS__", json.dumps(options, indent=2)
    )
    (out / "index.html").write_text(html)
    print(f"Built {out}/ ({len(APP_FILES)} app files, stlite from {stlite_url})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "dist", help="output directory")
    parser.add_argument("--stlite-url", default=STLITE_CDN, help="base URL of stlite's build/ folder")
    parser.add_argument("--pyodide-url", help="URL of pyodide.mjs (default: stlite's choice)")
    args = parser.parse_args()
    build(args.out, args.stlite_url, args.pyodide_url)


if __name__ == "__main__":
    main()
