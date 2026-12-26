"""Offline PDF checks for the 19 December 2026 atlas. Requires Poppler's pdftoppm."""

import json
import math
import subprocess
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://boulea7.github.io/one-way-feast/"
REPO = "https://github.com/Boulea7/one-way-feast"
RELEASE = REPO + "/releases/latest"
NOTICE = REPO + "/blob/main/NOTICE.txt"
OSM = "https://www.openstreetmap.org/copyright"
MOVIE = SITE + "?view=film"
BRANDS = ("kfc", "mcd", "both")


def reference_links(routes):
    report = REPO + "/blob/main/report/"
    expected = {
        1: [NOTICE],
        2: [SITE],
        3: [report + "roads.md"],
        4: [
            report + "coverage.md",
            SITE + "?view=coverage",
            "https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm",
            "https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm",
        ],
        8: [SITE + "?view=leg"],
        9: [report + "journey.md"],
        10: [report + "iceland.md", SITE + "?view=game"],
        11: [REPO + "/tree/main/solver/bound"],
        12: [MOVIE, MOVIE, RELEASE, NOTICE],
    }
    for i, b in enumerate(BRANDS, 5):
        expected[i] = [
            SITE + f"?view=leg&route={b}",
            SITE + f"?view=flight&cut={b}",
            RELEASE + f"/download/feast-{b}.zip",
            RELEASE + "/download/feast-plates.zip",
        ]
        expected[i].extend(SITE + f"?route={b}&view=stop&stop=" + routes[b][key] for key in ("first", "last"))
    expected[8].extend(
        SITE + "?view=stop&stop=" + routes["both"]["top_legs"][0][key] for key in ("origin", "destination")
    )
    for n in range(2, 13):
        expected[n].extend([NOTICE] if n in (3, 10) else [NOTICE, OSM, REPO])
    return expected


def check(path):
    pdf = PdfReader(path, strict=True)
    assert len(pdf.pages) == 12
    assert [pdf.get_destination_page_number(entry) for entry in pdf.outline] == list(range(12))
    routes = json.loads((ROOT / "data/summary.json").read_text(encoding="utf8"))["routes"]
    expected = reference_links(routes)
    pages = {page.indirect_reference.idnum: i for i, page in enumerate(pdf.pages, 1)}
    text = {}
    links = []
    jumps = 0
    fonts = set()
    for n, page in enumerate(pdf.pages, 1):
        text[n] = page.extract_text()
        if n > 1:
            assert "单程食旅" in text[n] and f"{n:02d}   /   12" in text[n]
        assert "\ufffd" not in text[n]
        for font in page["/Resources"]["/Font"].values():
            f = font.get_object()
            assert "/ToUnicode" in f and "/FontFile2" in f["/FontDescriptor"]
            fonts.add(f["/BaseFont"].split("+")[-1])
        boxes = []
        urls = []
        internal = []
        for ref in page["/Annots"]:
            ann = ref.get_object()
            assert ann["/Subtype"] == "/Link"
            x, y, r, t = ann["/Rect"]
            assert 0 <= x < r <= 900 and 0 <= y < t <= 506.25
            for a, b, c, d in boxes:
                assert x >= c or y >= d or r <= a or t <= b, (n, ann["/Rect"], (a, b, c, d))
            boxes.append((x, y, r, t))
            if "/Dest" in ann:
                internal.append(pages[ann["/Dest"][0].idnum])
            else:
                assert ann["/A"]["/S"] == "/URI"
                urls.append(ann["/A"]["/URI"])
        targets = ([2] if n >= 3 else []) + ([n + 1] if n < 12 else [])
        if n == 2:
            targets += list(range(3, 13))
        assert Counter(internal) == Counter(targets), (n, internal)
        assert Counter(urls) == Counter(expected[n]), (n, urls)
        jumps += len(internal)
        links.extend(urls)
    assert fonts == {
        "NotoSansSC-Regular",
        "NotoSansSC-Bold",
        "NotoSerifSC-ExtraBold",
        "SpaceGrotesk-SemiBold",
    }
    for n, b in enumerate(BRANDS, 5):
        route = routes[b]
        distance = route["distance_km"]
        lower = route["lower_km"]
        assert f"{route['stops']:,}" in text[2] and f"{distance:,.0f}" in text[2]
        assert f"{route['stops']:,}" in text[n] and f"{route['top_legs'][0]['km']:,.0f}" in text[n]
        for value in (distance, math.floor(lower * 100) / 100, math.ceil((distance - lower) * 100) / 100):
            assert f"{value:,.2f}" in text[11]
        assert f"{math.ceil((distance / lower - 1) * 10000) / 100:.2f}%" in text[11]
    for n, values in {
        4: ["265,246", "80.32%", "26.62%"],
        8: ["4,159.88", "15,391", "423 米"],
        9: ["30,098", "35,743", "35,744", "35.57%"],
        10: ["94.23", "95.72", "40,320"],
        12: ["65,843", "84 秒"],
    }.items():
        assert all(s in text[n] for s in values), n
    cv2.setNumThreads(1)
    for dpi in (96, 192):
        png = subprocess.check_output(
            ["pdftoppm", "-r", str(dpi), "-png", "-f", "12", "-singlefile", str(path)]
        )
        img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
        assert cv2.QRCodeDetector().detectAndDecode(img)[0] == MOVIE, dpi
    print(
        f"12 pages, {len(fonts)} embedded faces, {jumps} internal links, {len(links)} HTTPS links ({len(set(links))} distinct). QR decoded at 96 and 192 dpi."
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "pdf", type=Path, nargs="?", default=ROOT / ".local/deliverables/one-way-feast-atlas.pdf"
    )
    if not __debug__:
        raise RuntimeError("Run the verifier with assertions enabled.")
    check(parser.parse_args().pdf)
