"""Read the actual printed sheet, including the three raster codes."""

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
