"""The static (stlite) build must ship every module the app imports."""

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_web", ROOT / "scripts" / "build_web.py")
build_web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_web)


def test_build_includes_all_app_files(tmp_path):
    build_web.build(tmp_path, build_web.STLITE_CDN, None)

    html = (tmp_path / "index.html").read_text()
    options = json.loads(re.search(r"mount\((\{.*\}), document", html, re.S).group(1))

    # The browser entrypoint awaits app.main()
    entrypoint = options["entrypoint"]
    assert "await app.main()" in options["files"].pop(entrypoint)

    expected = {"app.py"} | {
        p.relative_to(ROOT).as_posix() for p in (ROOT / "src").rglob("*.py")
    }
    assert set(options["files"]) == expected
    for rel, spec_ in options["files"].items():
        assert (tmp_path / spec_["url"]).read_text() == (ROOT / rel).read_text()
