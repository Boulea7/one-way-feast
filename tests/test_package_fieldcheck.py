"""Synthetic archives and ticket PDF. No Git checkout or movie files needed."""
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
    ticket = work / pack.TICKETS
    ticket.write_bytes(b"%PDF-1.4\nexample ticket")
    files = {"feast-data.zip": {"NOTICE.txt": pack.release.NOTICE, "extra.csv": work / "extra.csv"},
             "feast-offline.zip": {"NOTICE.txt": pack.release.NOTICE, pack.TICKETS: ticket}}
    monkeypatch.setattr(pack, "manifests", lambda: files)
    return dest, work


def test_release(release):
    dest, work = release
    pack.build(dest)
    pack.build(dest, check=True)
    archives = ["feast-data.zip", "feast-offline.zip", "feast-routes.zip"]
    expected = [*archives, "one-way-feast-tickets.pdf"]
    assert sorted(p.name for p in dest.iterdir()) == [pack.SUMS, *expected]
    ticket = (dest / pack.TICKETS).read_bytes()
    assert ticket == (work / pack.TICKETS).read_bytes()
    for name in archives:
        with ZipFile(dest / name) as z:
            assert z.read("NOTICE.txt") == pack.release.NOTICE.read_bytes()
            if name == "feast-offline.zip":
                assert z.read(pack.TICKETS) == ticket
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


def test_standalone_ticket_check(release):
    dest, work = release
    pack.build(dest)
    ticket = dest / pack.TICKETS
    ticket.rename(work / "saved.pdf")
    with pytest.raises(ValueError, match="Missing regular file: one-way-feast-tickets.pdf"):
        pack.build(dest, check=True)
    assert not ticket.exists()
    ticket.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Stale file: one-way-feast-tickets.pdf"):
        pack.build(dest, check=True)
    assert ticket.read_bytes() == b"changed"


def test_web_version(tmp_path):
    index = tmp_path / "index.html"
    web = {name: tmp_path / name for name in ("atlas.js", "tour.js", "atlas.css", "icon.svg")}
    for path in web.values():
        path.write_bytes(b"demo")
    payload = {"directory": {"citations": {"C23": "sample"}},
               "editions": {"stats": {"fieldcheck": {"n": 1}},
                            "plans": {"fieldcheck": dict.fromkeys(pack.release.MODES)}}}
    body = base64.b64encode(gzip.compress(json.dumps(payload).encode()))
    web["tour.js"].write_bytes(b'window.FEAST="' + body + b'";')
    index.write_text(" ".join(f"./{n}?v={pack.release.digest(p)[:12]}" for n, p in web.items()))
    web["index.html"] = index
    summary = tmp_path / "summary.json"
    ledger = tmp_path / "citations.csv"
    ledger.write_text("code,station_id\nC23,sample\n")
    data = {pack.DATA + summary.name: summary, "sources/regional/citations.csv": ledger}
    summary.write_text('{"n":1}')
    pack.verify_web(web, data)
    ledger.write_text("code,station_id\nC23,inconsistent\n")
    with pytest.raises(ValueError, match="citations"):
        pack.verify_web(web, data)
    ledger.write_text("code,station_id\nC23,sample\n")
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


def test_zero_pairs_follow_the_link_in_the_data_guide(tmp_path):
    import json

    pairs = pack.ROOT / pack.PAIRS
    supplement = pack.ROOT / pack.SUPPLEMENT
    records = json.loads(pairs.read_text()) + json.loads(supplement.read_text())
    sources = {stop["file"]: pack.ROOT / stop["file"]
               for group in records for stop in group["stops"]}
    data = {pack.PAIRS: pairs, pack.SUPPLEMENT: supplement, **sources}
    with pytest.raises(ValueError, match="Missing gallery or supplement"):
        pack.verify_pairs({pack.PAIRS: pairs, **sources})
    pack.verify_pairs(data)
    ref = records[0]["stops"][0]["file"]
    with pytest.raises(ValueError, match="Missing pair source"):
        pack.verify_pairs({k: v for k, v in data.items() if k != ref})
    short = tmp_path / "stub"
    short.write_text("")
    with pytest.raises(ValueError, match="Stale pair citation"):
        pack.verify_pairs({**data, ref: short})
