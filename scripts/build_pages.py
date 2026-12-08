#!/usr/bin/env python3
"""Build a self-contained GitHub Pages site in a new output directory."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.27.7"
CORE_SHA256 = "9bc8f127db6c590b191b9aee754022cb41b1a36c7bac233776c11c5ecb541be8"
CORE_FILES = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
LICENSES = {
    "pyodide": (
        f"https://raw.githubusercontent.com/pyodide/pyodide/{VERSION}/LICENSE",
        "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5",
    ),
    "python": (
        "https://raw.githubusercontent.com/python/cpython/v3.12.7/LICENSE",
        "3b2f81fe21d181c499c59a256c8e1968455d6689d269aa85373bfb6af41da3bf",
    ),
    "emscripten": (
        "https://raw.githubusercontent.com/emscripten-core/emscripten/3.1.58/LICENSE",
        "620a78084fc7ca97c0b5dea9abf891f3ffcadfdbf305276f099c9c4e12fc1d86",
    ),
}


def download(url, digest):
    request = Request(url, headers={"User-Agent": "pencil-sketch-svg-pages"})
    with urlopen(request, timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch for {url}")
    return data


def bundle_runtime(runtime):
    runtime.mkdir()
    release = f"https://github.com/pyodide/pyodide/releases/download/{VERSION}"
    core = download(f"{release}/pyodide-core-{VERSION}.tar.bz2", CORE_SHA256)
    with tarfile.open(fileobj=io.BytesIO(core), mode="r:bz2") as archive:
        for name in CORE_FILES:
            with archive.extractfile(f"pyodide/{name}") as source:
                (runtime / name).write_bytes(source.read())

    # This Pyodide release's two wheels have no additional dependencies.
    lock = json.loads((runtime / "pyodide-lock.json").read_text(encoding="utf-8"))
    for name in ("numpy", "fonttools"):
        wheel = lock["packages"][name]
        if wheel["depends"]:
            raise ValueError(f"Bundle the dependencies of {name} before updating Pyodide")
        filename = wheel["file_name"]
        url = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/{filename}"
        (runtime / filename).write_bytes(download(url, wheel["sha256"]))
    for name, (url, digest) in LICENSES.items():
        (runtime / f"LICENSE-{name}.txt").write_bytes(download(url, digest))


def build(output):
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError(f"Choose a new or empty output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        site = Path(work) / "site"
        site.mkdir()
        bundle_runtime(site / "runtime")
        html = (ROOT / "assets/generator.html").read_text(encoding="utf-8")
        marker = '<meta name="pencil-engine" content="local">'
        if html.count(marker) != 1:
            raise ValueError("The generator template is missing its local/browser mode marker")
        (site / "index.html").write_text(html.replace(marker, marker.replace('"local"', '"browser"')), encoding="utf-8")
        for src, dest in (
            ("assets/interface.js", "interface.js"),
            ("assets/browser-renderer.js", "browser-renderer.js"),
            ("assets/pencil-worker.js", "pencil-worker.js"),
            ("scripts/pencil_strokes.py", "pencil_strokes.py"),
            ("scripts/browser_render.py", "browser_render.py"),
            ("examples/route.svg", "example.svg"),
            ("examples/route-pencil.svg", "example-pencil.svg"),
        ):
            shutil.copyfile(ROOT / src, site / dest)
        site.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output.resolve())
