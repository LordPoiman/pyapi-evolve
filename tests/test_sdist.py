from __future__ import annotations

import io
import json
import tarfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from pyapi_evolve.history import sdist_source
from pyapi_evolve.history.sdist_source import (
    fetch_corpus,
    fetch_sdist,
    load_corpus,
    pick_sdist,
    rewrite_for_mirror,
)


def _make_sdist_bytes(top: str = "demo-1.0.0") -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        files = {
            f"{top}/PKG-INFO": b"Metadata-Version: 2.1\nName: demo\nVersion: 1.0.0\n",
            f"{top}/demo/__init__.py": b"from .mod import answer\n",
            f"{top}/demo/mod.py": b"def answer():\n    return 42\n",
        }
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


class _Handler(BaseHTTPRequestHandler):
    requests: list[str] = []
    archive = b""
    meta = b""

    def do_GET(self):  # noqa: N802
        type(self).requests.append(self.path)
        if self.path == "/demo/json":
            self._send(200, "application/json", self.meta)
        elif self.path == "/packages/aa/demo-1.0.0.tar.gz":
            self._send(200, "application/gzip", self.archive)
        else:
            self._send(404, "text/plain", b"not found")

    def _send(self, code: int, ctype: str, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # silence test output
        pass


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    archive = _make_sdist_bytes()
    meta = json.dumps(
        {
            "releases": {
                "1.0.0": [
                    {
                        "packagetype": "sdist",
                        "filename": "demo-1.0.0.tar.gz",
                        "url": "http://files.pythonhosted.org/packages/aa/demo-1.0.0.tar.gz",
                    }
                ],
                "0.9.0": [
                    {
                        "packagetype": "bdist_wheel",
                        "filename": "demo-0.9.0-py3-none-any.whl",
                        "url": "http://files.pythonhosted.org/packages/bb/demo-0.9.0-py3-none-any.whl",
                    }
                ],
            }
        }
    ).encode("utf-8")

    handler = type("Handler", (_Handler,), {"requests": [], "archive": archive, "meta": meta})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}", handler
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_rewrite_for_mirror():
    url = "https://files.pythonhosted.org/packages/aa/demo-1.0.0.tar.gz"
    assert rewrite_for_mirror(url, "https://pypi.tuna.tsinghua.edu.cn/pypi") == (
        "https://pypi.tuna.tsinghua.edu.cn/packages/aa/demo-1.0.0.tar.gz"
    )
    assert rewrite_for_mirror(url, "https://pypi.org/pypi") == url
    assert rewrite_for_mirror("https://example.org/x.tar.gz", "https://mirror.local/pypi") == (
        "https://example.org/x.tar.gz"
    )


def test_pick_sdist_prefers_tar_gz_and_validates():
    meta = {
        "releases": {
            "1.0": [
                {"packagetype": "sdist", "filename": "x-1.0.zip", "url": "http://a/x.zip"},
                {"packagetype": "sdist", "filename": "x-1.0.tar.gz", "url": "http://a/x.tar.gz"},
                {"packagetype": "bdist_wheel", "filename": "x-1.0-py3-none-any.whl", "url": "http://a/x.whl"},
            ],
            "2.0": [{"packagetype": "bdist_wheel", "filename": "x-2.0-py3-none-any.whl", "url": "http://a/x.whl"}],
        }
    }
    picked = pick_sdist(meta, "1.0")
    assert picked.filename == "x-1.0.tar.gz"
    with pytest.raises(LookupError):
        pick_sdist(meta, "2.0")
    with pytest.raises(LookupError):
        pick_sdist(meta, "missing")


def test_fetch_sdist_downloads_extracts_and_caches(tmp_path, server):
    base, handler = server
    out = tmp_path / "corpus"
    root = fetch_sdist("demo", "1.0.0", out, index_url=base, timeout=10)
    assert root == out / "demo" / "versions" / "1.0.0" / "demo-1.0.0"
    assert (root / "demo" / "mod.py").exists()
    marker = out / "demo" / "versions" / "1.0.0" / ".fetched.json"
    assert marker.exists()
    info = json.loads(marker.read_text(encoding="utf-8"))
    assert info["root"] == "demo-1.0.0" and info["sdist"] == "demo-1.0.0.tar.gz"
    assert handler.requests == ["/demo/json", "/packages/aa/demo-1.0.0.tar.gz"]

    # Second call uses the cache: no further HTTP requests.
    root2 = fetch_sdist("demo", "1.0.0", out, index_url=base, timeout=10)
    assert root2 == root
    assert handler.requests == ["/demo/json", "/packages/aa/demo-1.0.0.tar.gz"]

    # The fetched snapshot can be extracted end-to-end.
    from pyapi_evolve.extract import extract_snapshot

    snap = extract_snapshot(root, "demo", "1.0.0")
    assert "demo.mod.answer" in snap.symbols
    # a package __init__ without __all__ re-exports its relative imports
    assert snap.symbols["demo.answer"].kind == "reexport"


def test_fetch_corpus_reports_errors_and_limit(tmp_path, server):
    base, _ = server
    results = fetch_corpus(
        {"demo": ["1.0.0", "9.9.9"]}, tmp_path / "c", index_url=base, timeout=10
    )
    assert len(results) == 2
    assert results[0]["status"] == "ok" and results[0]["path"].endswith("demo-1.0.0")
    assert results[1]["status"].startswith("error:")

    results_limited = fetch_corpus(
        {"demo": ["1.0.0"]}, tmp_path / "c2", index_url=base, limit=1, timeout=10
    )
    assert len(results_limited) == 1


def test_load_corpus(tmp_path):
    path = tmp_path / "corpus.toml"
    path.write_text(
        'title = "demo"\n\n[projects]\nrequests = ["2.31.0", "2.32.0"]\nclick = ["8.0.0"]\n',
        encoding="utf-8",
    )
    corpus = load_corpus(path)
    assert corpus == {"requests": ["2.31.0", "2.32.0"], "click": ["8.0.0"]}
    bad = tmp_path / "bad.toml"
    bad.write_text("[projects]\nx = [1, 2]\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_corpus(bad)


def test_safe_extract_rejects_path_traversal(tmp_path):
    archive = tmp_path / "evil.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        data = b"evil"
        info = tarfile.TarInfo("../evil.txt")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    dest = tmp_path / "dest"
    dest.mkdir()
    with pytest.raises(ValueError):
        sdist_source._safe_extract_tar(archive, dest)
    assert not (tmp_path / "evil.txt").exists()
