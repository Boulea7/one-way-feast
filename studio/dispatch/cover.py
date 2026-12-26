"""Set Chinese and English titles over the rendered still without replacing the map."""
import argparse
import sys
from pathlib import Path

import skia as sk

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "film"))
from graphics import Frame, paint

INK, RED, GOLD, DARK = 0xff202124, 0xffe4002b, 0xffffbc0d, 0xff3a3731


def mark(f, left, top):
    f.c.save()
    f.c.translate(left, top)
    f.c.scale(2.85, 2.85)
    f.rect(0, 0, 64, 64, RED, r=16)
    pen = paint(GOLD,1,3.5)
    f.dot(32,32,23,GOLD,stroke=3.5)
    path = sk.Path()
    path.moveTo(24,17).lineTo(24,26).quadTo(24,31,30,31).quadTo(36,31,36,26).lineTo(36,17)
    path.moveTo(30,17).lineTo(30,44)
    path.moveTo(22,43).cubicTo(27,48,39,45,44,38)
    path.moveTo(9,40).cubicTo(1,42,3,52,20,49).cubicTo(36,47,65,29,59,21).lineTo(54,20)
    f.c.drawPath(path,pen)
    f.c.restore()
    f.text("单程食旅",left+228,top+83,91,"bold",INK,space=12)
    f.text("ONE WAY FEAST",left+231,top+159,42,"mono",DARK,space=6)


def draw(source, en=False, w=3840):
    f = Frame(source.parent,width=w)
    f.image(source)
    # Soft, warm daylight lifts the stock without tinting the foreground props.
    f.fade(0,0,1810,0,.94,0,0xfffffbf2)
    mark(f,228,241)
    if en:
        for line, y, col in [("Every stop.",785,INK),("One way.",1065,RED)]:
            f.text(line,212,y,245,"digits",col,space=-7)
        f.text("How far would you go?",230,1306,100,"digits",INK,space=-2)
    else:
        f.text("吃遍全球，",202,828,292,"bold",INK,space=-13)
        f.text("要走多远？",202,1174,292,"bold",RED,space=-13)
        f.text("从一家店出发，每家只去一次。",229,1403,75,"medium",DARK)
    for x in [230,258,286]:
        f.rect(x,1609,15,57,RED)
    f.text("THREE ROUTES" if en else "三条路线",343,1661,64,"digits" if en else "bold",INK,space=3)
    end=1425
    f.line(866 if en else 668,1638,end,1638,INK,.35,2)
    for i, label in enumerate(("McDonald’s","KFC","Both") if en else ("麦当劳","肯德基","两家一起")):
        x=[225,800,1140][i] if en else 225+410*i
        if i != 1:
            y=1794 if i==0 else 1776
            f.line(x,y,x+83,y,GOLD,sw=11)
            f.dot(x+83,y,17,GOLD)
        if i:
            y = 1794 if i==1 else 1821
            for a in range(3):
                f.rect(x+27*a,y-5,18,10,RED)
            f.rect(x+68,y-15,30,30,RED,r=2)
        f.text(label,x+130,1825,69,"digits" if en else "bold",INK)
    f.text("© OpenStreetMap contributors · ODbL 1.0",232,2028,39,"latin",DARK,.83)
    return f


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--en",action="store_true")
    p.add_argument("--width",type=int,default=3840)
    args=p.parse_args()
    draw(args.source,args.en,args.width).save(args.output,94)
