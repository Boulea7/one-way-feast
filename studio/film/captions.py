"""Frame-accurate caption artwork, WebVTT and MP4 chapter labels."""
import argparse
import json
from pathlib import Path

from graphics import PROJECT, W, H, Frame, PAPER, INK, paint, font, width, smooth

CUES=json.loads(Path(__file__).with_name("subtitles.json").read_text(encoding="utf-8"))
CHAPTERS=[(0,"吃遍全球"),(7,"八万多家店"),(14,"三条支路"),(24,"四份数据"),(32,"球面最短弧"),
          (44,"冰岛八站"),(54,"三条路线"),(66,"跨越太平洋"),(74,"每天三家"),(80,"制作与来源")]


def tc(t,sep):
    minutes,ms=divmod(round(t*1000),60000)
    seconds,ms=divmod(ms,1000)
    return f"00:{minutes:02d}:{seconds:02d}{sep}{ms:03d}"


def track(path,english=False,*,cues=CUES,seconds=84):
    vtt=path.suffix==".vtt"
    sep="." if vtt else ","
    records=["WEBVTT"] if vtt else []
    stop=0
    for i,(start,end,cn,en) in enumerate(cues,1):
        if not stop<=start<end<=seconds:
            raise ValueError(f"Subtitle collision at cue {i}")
        stop=end
        text=en if english else cn
        if len(text.splitlines())>2 or any(len(line)>44 for line in text.splitlines()):
            raise ValueError(f"Review line breaks at cue {i}")
        records.append(f"{i}\n{tc(start,sep)} --> {tc(end,sep)}\n{text}")
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text("\n\n".join(records)+"\n",encoding="utf-8")


def chapter_file(path,*,chapters=CHAPTERS,seconds=84,name="单程食旅 · One Way Feast"):
    lines=[";FFMETADATA1","title="+name,"artist=Boulea7",
           "comment=© OpenStreetMap contributors · ODbL 1.0 · github.com/Boulea7/one-way-feast"]
    for (s,title),e in zip(chapters,[i for i,_ in chapters[1:]]+[seconds]):
        lines.extend(["[CHAPTER]","TIMEBASE=1/1000",f"START={s*1000}",f"END={e*1000}","title="+title])
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")


def caption(f,t,*,cues=CUES):
    for start,end,cn,_ in cues:
        if not start<=t<end: continue
        a=smooth((t-start+.042)/.105)*smooth((end-t+.028)/.094)
        size=80
        # A wide, restrained lower vignette avoids throwing a box over the plate.
        y=1947
        f.c.save()
        f.c.translate(0,1945-.21*H/2)
        f.c.scale(1,.21)
        f.haze(W/2,H/2,1807,INK,.60*a)
        f.c.restore()
        txt=cn.removesuffix("。")
        text_font=font("medium",size)
        x=(W-width(txt,size,"medium"))/2
        if x<175: raise ValueError(cn)
        f.c.drawString(txt,x,y,text_font,paint(INK,.67*a,6,3))
        f.c.drawString(txt,x,y,text_font,paint(PAPER,a))
        break


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=PROJECT/"docs")
    p.add_argument("--art",type=Path,default=Path.home()/".cache/one-way-feast/art")
    p.add_argument("--preview",nargs="+",type=float)
    a=p.parse_args()
    track(a.output/"film.vtt")
    track(a.output/"film.en.vtt",True)
    if a.preview:
        for t in a.preview:
            f=Frame(a.art)
            f.image(a.art/f"edit/picture/shot_{round(t*24):04d}.png")
            caption(f,t)
            f.save(a.art/f"edit/layout/caption-{t:.2f}.jpg")
