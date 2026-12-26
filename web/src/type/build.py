"""Rebuild the two small, static heading faces from local atlas fonts."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from string import digits, punctuation

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
FACES = (
    ("NotoSerifSC", "050080d9255a86808f2945bffac582b31ef32bc36411ce29563b4961670c66f9",
     "Headline", 800),
    ("NotoSansSC", "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
     "Wordmark", 850),
)
TEXT = (
    "吃遍全球，要走多远？跨越太平洋大西洋单程食旅环球路线从零米到月亮"
    "环球美食地图只吃麦当劳只吃肯德基两家一起"
    "　、。；：？！「」『』（）《》〈〉【】〔〕“”‘’·…—–‐‑，．％／～＋－＆ "
    + digits + punctuation
)


def make_face(path, digest, face, weight):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected source font: {path}")
    font = TTFont(path, recalcTimestamp=False)
    if font["name"].getDebugName(0) not in (HERE / "OFL.txt").read_text(encoding="utf-8"):
        raise ValueError(f"Missing copyright notice for {face}")

    # Limit the variable font to its actual horizontal display glyphs first.
    options = subset.Options()
    options.hinting = False
    options.layout_features = ["halt"]
    options.drop_tables += ["BASE", "vhea", "vmtx"]
    options.name_IDs = [0, 5, 7, 8, 9, 10, 11, 12, 13, 14]
    cutter = subset.Subsetter(options=options)
    cutter.populate(text=TEXT)
    cutter.subset(font)
    instantiateVariableFont(font, {"wght": weight}, inplace=True)
    if "STAT" in font:
        del font["STAT"]

    family = f"Feast {face}"
    postscript = f"Feast{face}-{weight}"
    # Remove the variable face's default style labels (Thin / ExtraLight).
    font["name"].names = [r for r in font["name"].names if r.nameID <= 14]
    names = {1: family, 2: "Bold", 3: f"1.0;{postscript}", 4: f"{family} Bold", 6: postscript}
    for key, name in names.items():
        font["name"].setName(name, key, 3, 1, 0x409)
    font["head"].macStyle |= 1
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~64) | 32
    font.flavor = "woff2"
    data = BytesIO()
    font.save(data)
    font.close()

    data.seek(0)
    saved = TTFont(data)
    if saved["name"].getBestFamilyName() != family or saved["name"].getBestSubFamilyName() != "Bold":
        raise ValueError(f"Unexpected style metadata for {family}")
    missing = set(TEXT).difference(map(chr, saved.getBestCmap()))
    if missing or "fvar" in saved or saved["OS/2"].usWeightClass != weight:
        raise ValueError(f"Invalid subset for {family}, missing glyphs: {missing}")
    if not any(f.FeatureTag == "halt" for f in saved["GPOS"].table.FeatureList.FeatureRecord):
        raise ValueError(f"Missing punctuation spacing for {family}")
    return data.getvalue()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Directory containing the original variable TTFs")
    parser.add_argument("--check", action="store_true", help="Compare the WOFF2 files without writing")
    args = parser.parse_args()
    for source, digest, face, weight in FACES:
        result = make_face(args.source / f"{source}.ttf", digest, face, weight)
        target = HERE / f"{face.lower()}.woff2"
        if args.check:
            if target.read_bytes() != result:
                raise ValueError(f"Regenerate {target.name}")
        else:
            target.write_bytes(result)
        print(f"{target.name}  {len(result)} bytes  {sha256(result).hexdigest()}")
