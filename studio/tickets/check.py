"""Read the actual printed sheet, including the three raster codes."""

import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
from pypdf import PdfReader

cv2.setNumThreads(1)
pdf = Path(sys.argv[1])
doc = PdfReader(pdf)
assert len(doc.pages) == 2
W, H = map(float, (doc.pages[0].mediabox.width, doc.pages[0].mediabox.height))
assert math.isclose(W, 297 * 72 / 25.4, abs_tol=0.01) and math.isclose(H, 210 * 72 / 25.4, abs_tol=0.01)
keys = ["both", "mcd", "kfc"]
root = "https://boulea7.github.io/one-way-feast/?edition=fieldcheck"
w = (W - 2 * 31.5 - 32) / 3
h = w * 1.25
tt = (H - h) / 2
for j, p in enumerate(doc.pages):
    assert list(p.mediabox) == list(doc.pages[0].mediabox)
    assert not p.rotation and "单程食旅" in p.extract_text()
    urls = [a.get_object() for a in p["/Annots"]]
    assert len(urls) == 5
    assert [link["/A"]["/URI"] for link in urls[3:]] == [
        "https://github.com/Boulea7/one-way-feast/blob/v1.8.1/NOTICE.txt",
        "https://github.com/Boulea7/one-way-feast/tree/v1.8.1/data/fieldcheck",
    ]
    for i, key in enumerate(keys if not j else keys[::-1]):
        expected = (
            (root + ("" if key == "both" else "&route=" + key))
            if not j
            else root + "&route=" + key + "&view=leg"
        )
        assert urls[i]["/A"]["/URI"] == expected
        assert all(
            abs(a - b) < 0.02
            for a, b in zip(urls[i]["/Rect"], [31.5 + i * (w + 16), tt, 31.5 + i * (w + 16) + w, tt + h])
        )
    print("page", j + 1, "links", len(urls), "register OK")
# Check the rendered page independently of the generator and its summary.
reverse = doc.pages[1].extract_text().replace(" ", "")
front = doc.pages[0].extract_text().replace(" ", "")
assert all("V1.8.1" in page and "2026.12.29" in page for page in (front, reverse)), "Stale print edition"
published = json.loads(Path("data/fieldcheck/summary.json").read_text())["routes"]
assert all(f'{published[key]["gap_ceiling_pct"]:.2f}%' in reverse for key in keys), "Stale gap"
labels = {"both": "两家一起", "mcd": "麦当劳", "kfc": "肯德基"}
distances, maxima = {}, {}
for key in keys:
    with Path(f"data/fieldcheck/{key}.csv").open() as stream:
        rows = csv.DictReader(stream)
        longest = max(rows, key=lambda row: float(row["leg_km"]))
        distance = float(longest["leg_km"])
        seq = int(longest["seq"])
        maxima[key] = distance, seq
        assert f"{distance:,.2f}km" in reverse
        assert all(f"第{i:,}站" in reverse for i in (seq - 1, seq))
        stream.seek(0)
        distances[key] = sum(float(row["leg_km"]) for row in csv.DictReader(stream))
winner = max(keys, key=lambda key: maxima[key][0])
distance, seq = maxima[winner]
assert f"{distance:,.0f}km" in reverse and f"{labels[winner]}第{seq - 1:,}站到下一站" in reverse
separate = distances["kfc"] + distances["mcd"]
saved = separate - distances["both"]
assert f"{saved:,.0f}km" in front and f"{saved / separate:.2%}" in front
assert f"{distances['both']:,.0f}公里" in front
print("Legs and savings match the three itineraries")
with tempfile.TemporaryDirectory() as cache:
    for dpi in [200, 240, 300]:
        prefix = Path(cache) / str(dpi)
        subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-f",
                "1",
                "-l",
                "1",
                "-singlefile",
                "-r",
                str(dpi),
                str(pdf),
                str(prefix),
            ],
            check=True,
        )
        img = cv2.imread(str(prefix.with_suffix(".png")), cv2.IMREAD_GRAYSCALE)
        s = dpi / 72
        for i, key in enumerate(keys):
            x = 31.5 + i * (w + 16)
            chip = img[
                int((tt + 0.72 * h) * s) : int((tt + 0.94 * h) * s),
                int((x + 0.722 * w) * s) : int((x + 0.975 * w) * s),
            ]
            code = cv2.QRCodeDetector().detectAndDecode(chip)[0]
            print(dpi, key, code)
            assert code == root + ("" if key == "both" else "&route=" + key)
