"""Small synthetic three-archive release. No Git checkout or movie files needed."""
import base64
import gzip
import json
from zipfile import ZipFile

import pytest

from tests.test_export_fieldcheck import inputs
from tools import package_fieldcheck as pack


@pytest.fixture
def release(inputs, monkeypatch):
    dest, work, previous = inputs
    exporter = pack.routes.build
    monkeypatch.setattr(pack.routes, "build", lambda folder, check: exporter(folder, work, previous, check))
    files = {"feast-data.zip": {"NOTICE.txt": pack.release.NOTICE, "extra.csv": work / "extra.csv"},
             "feast-offline.zip": {"NOTICE.txt": pack.release.NOTICE}}
    monkeypatch.setattr(pack, "manifests", lambda: files)
    return dest, work


def test_release(release):
    dest, work = release
    pack.build(dest)
    pack.build(dest, check=True)
    expected = ["feast-data.zip", "feast-offline.zip", "feast-routes.zip"]
    assert sorted(p.name for p in dest.iterdir()) == [pack.SUMS, *expected]
    for name in expected:
        with ZipFile(dest / name) as z:
            assert z.read("NOTICE.txt") == pack.release.NOTICE.read_bytes()
    hashes = dest / pack.SUMS
    assert hashes.read_text().splitlines() == [f"{pack.release.digest(dest / n)}  {n}" for n in expected]
    hashes.write_bytes(b"")
    with pytest.raises(ValueError, match="Stale SHA256SUMS"):
        pack.build(dest, check=True)
    assert not hashes.read_bytes()
    with ZipFile(dest / "feast-data.zip", "a") as z:
        z.writestr("local.txt", "private")
    with pytest.raises(ValueError, match="Unexpected members"):
        pack.build(dest, check=True)
    before = {p.name: p.read_bytes() for p in dest.iterdir()}
    (work / "summary.json").write_text("{}")
    with pytest.raises(ValueError, match="Stale file"):
        pack.build(dest)
    assert before == {p.name: p.read_bytes() for p in dest.iterdir()}


def test_web_version(tmp_path):
    index = tmp_path / "index.html"
    web = {name: tmp_path / name for name in ("atlas.js", "tour.js", "atlas.css", "icon.svg")}
    for path in web.values():
        path.write_bytes(b"demo")
    payload = {"editions": {"stats": {"fieldcheck": {"n": 1}},
                            "plans": {"fieldcheck": dict.fromkeys(pack.release.MODES)}}}
    body = base64.b64encode(gzip.compress(json.dumps(payload).encode()))
    web["tour.js"].write_bytes(b'window.FEAST="' + body + b'";')
    index.write_text(" ".join(f"./{n}?v={pack.release.digest(p)[:12]}" for n, p in web.items()))
    web["index.html"] = index
    summary = tmp_path / "summary.json"
    data = {pack.DATA + summary.name: summary}
    summary.write_text('{"n":1}')
    pack.verify_web(web, data)
    summary.write_text('{"n":2}')
    with pytest.raises(ValueError, match="Rebuild docs"):
        pack.verify_web(web, data)
    web["atlas.js"].write_bytes(b"new")
    with pytest.raises(ValueError, match="Rebuild index"):
        pack.verify_web(web, data)


def test_private_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(pack, "ROOT", tmp_path.resolve())
    path = tmp_path / "input.csv.gz"
    for value in [b"/Users/" + b"demo/notes", b"ghp_" + b"x"*36]:
        path.write_bytes(gzip.compress(value))
        with pytest.raises(ValueError, match="Review credentials"):
            pack.review(path.name, path)
    path.write_bytes(gzip.compress(b"https://example.org/"))
    pack.review(path.name, path)
