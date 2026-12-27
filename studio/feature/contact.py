"""Make a twelve-shot 4K contact print from the decoded clean master."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from artwork import FPS, RICE, PEARL, WARM, BLACK
from graphics import Frame, emblem
from render import CUTS
from transcode import verify

# Centre frame of a characteristic beat in each set, measured on the final edit.
PICKS = [
    (4.63, "里程表没动", "POSTMARK"),
    (13.71, "同一层，两家店", "WROCLAW"),
    (28.37, "公路的尽头", "KAUAI"),
    (40.75, "三个尽头", "BRIDGES"),
    (51.79, "换一架纸飞机", "ORIGAMI"),
    (93.29, "三趟环游", "PASSAGE"),
    (104.83, "多绕一百六十二公里", "BRAZIL"),
    (114.20, "只多九米", "THE MALL"),
    (136.75, "还差一点到月亮", "ORRERY"),
    (148.70, "八站的排列", "ICELAND"),
    (155.38, "还能缩短多少", "BOUNDS"),
    (171.58, "六十年后的晚饭", "SUPPER"),
]


def print_sheet(movie, out):
    verify(movie, "clean")
    paper = Frame(None)
    paper.c.clear(BLACK)
    emblem(paper, 100, 72, 1.85, 1)
    paper.text("从零米到月亮", 256, 162, 102, "title", RICE, space=7)
    paper.text("POSTMARKED MOON", 1014, 158, 54, "digits", WARM, space=5)
    paper.text("ONE WAY FEAST     /     03:00     /     4K     /     24 FPS", 3730, 157,
               38, "mono", PEARL, align="r")
    with tempfile.TemporaryDirectory() as temp:
        for i, (cut, (s, label, slug)) in enumerate(zip(CUTS, PICKS, strict=True)):
            n = round(s*FPS)
            if not cut.start*FPS <= n < cut.end*FPS:
                raise ValueError(cut.name)
            still = Path(temp)/f"{cut.name}.png"
            # Round down to the microsecond so seeking never skips a selected frame.
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "2",
                            "-filter_threads", "1", "-ss", f"{n*1000000//FPS}us", "-i", movie,
                            "-map", "0:v:0", "-frames:v", "1", "-vf", "scale=880:495:flags=lanczos",
                            "-threads:v", "1", still], check=True)
            x, y = 106 + (i%4)*916, 243 + (i//4)*600
            paper.image(still, x, y, 880, 495)
            paper.text("%02d:%02d" % divmod(cut.start, 60), x, y+553, 34, "mono", WARM)
            paper.text(label, x+145, y+553, 40, "medium", RICE)
            paper.text(slug, x+880, y+551, 29, "mono", PEARL, .81, "r", 3)
    paper.line(106, 2045, 3734, 2045, PEARL, .27, 2)
    paper.text("boulea7.github.io/one-way-feast", 106, 2115, 34, "mono", PEARL)
    paper.text("© OpenStreetMap contributors   /   ODbL 1.0      ·      Natural Earth      ·      Iceland relief by Náttúrufræðistofnun   /   CC BY 4.0",
               3734, 2113, 29, "latin", PEARL, .9, "r")
    paper.save(out, 96)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    d = p.parse_args().folder
    print_sheet(d/"one-way-feast-moon-4k.mp4", d/"one-way-feast-moon-contact.jpg")
