"""Build the frame index, atlas preview and release artwork from the picture lock."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

from artwork import CHAPTERS, FPS, PROJECT, SECONDS, RICE, PEARL, WARM, BLACK, credit, text
from graphics import Frame, emblem
from render import SHOTS, inspect


def index(art, path):
    # Use the exact displayed station from the composited frame. The aircraft may
    # still be between islands, and the fast-forward covers many stops per frame.
    plan = json.loads((art/"passage/journey.json").read_text())
    cut = SHOTS["passage"]
    assert len(plan["frames"]) == cut.count
    routes = {}
    for key in ("kfc", "mcd", "both"):
        src = PROJECT/f"data/revised/{key}.csv"
        assert hashlib.sha256(src.read_bytes()).hexdigest() == plan["routes"][key]["route_sha256"]
        with src.open(encoding="utf-8-sig", newline="") as f:
            routes[key] = [r["id"] for r in csv.DictReader(f)]
    trips = []
    for i, row in enumerate(plan["frames"]):
        key, seq = row["route"], row["seq"]
        assert row["frame"] == i+1 and 1 <= seq <= len(routes[key])
        assert routes[key][seq-1] == row["id"]
        if not trips or trips[-1]["route"] != key:
            assert i % FPS == 0
            trips.append({"route":key, "start":cut.start+i//FPS, "visits":[]})
        trips[-1]["visits"].append(seq)
    assert [t["route"] for t in trips] == list(routes)
    for trip in trips:
        seq = trip["visits"]
        assert seq == sorted(seq) and seq[0] == 1 and seq[-1] == len(routes[trip["route"]])
        assert trip["start"] in dict(CHAPTERS)
    data = {"duration":SECONDS, "fps":FPS, "chapters":[{"t":t, "title":title} for t,title in CHAPTERS],
            "trips":trips}
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",",":"))+"\n", encoding="utf-8")


def poster(art, path, *, width=3840, english=False):
    # Retain the last shot's framing. Leave its desk clear for the calendar, and
    # reserve the curtain for a larger title than the film's credit roll permits.
    f = Frame(art, width=width)
    f.image(art/"sundial/frames/shot_0489.png")
    f.fade(0,0,1900,0,.66,0,BLACK)
    emblem(f,155,259,1.57,1)
    if english:
        text(f,"ONE WAY FEAST",290,360,79,"digits",RICE,track=9)
        text(f,"Postmarked",144,831,244,"display",RICE)
        text(f,"Moon",140,1170,348,"display",WARM)
        text(f,"66,415 STOPS   /   THREE ROUTES",162,1338,54,"mono",PEARL,track=1)
    else:
        text(f,"单程食旅",286,345,95,"bold",RICE,track=15)
        text(f,"ONE WAY FEAST",288,425,45,"mono",WARM,track=5)
        text(f,"从零米",135,817,307,"title",RICE,track=8)
        text(f,"到月亮",135,1172,307,"title",WARM,track=8)
        text(f,"66,415 家店   /   3 条路线   /   1 趟旅程",162,1338,55,"medium",PEARL,track=1)
    credit(f,"sundial",20.)
    f.save(path,98)


def pictures(art, docs, dest):
    feed = art/"sundial/frames"
    screen = docs/"screen"
    screen.mkdir(parents=True, exist_ok=True)
    if not all(inspect(feed/f"shot_{n:04d}.png") for n in range(322,490)):
        raise ValueError("Finish rendering the final reveal first")
    ff = ["ffmpeg","-nostdin","-xerror","-loglevel","error","-y","-threads","2","-filter_threads","2"]
    subprocess.run(["cwebp","-quiet","-q","91","-resize","1600","900",
                    feed/"shot_0489.png","-o",screen/"moon.webp"],check=True)
    # A seven-second silent pull-back, fetched only on hover or keyboard focus.
    subprocess.run(ff+["-framerate",str(FPS),"-start_number","322","-i",feed/"shot_%04d.png",
        "-frames:v","168","-vf","scale=1280:720:out_color_matrix=bt709:flags=lanczos,setsar=1",
        "-an","-c:v","libx264","-crf","18","-maxrate","3600k","-bufsize","3600k",
        "-pix_fmt","yuv420p","-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709",
        "-threads:v","3","-movflags","+faststart",screen/"moon-loop.mp4"],check=True)
    dest.mkdir(parents=True, exist_ok=True)
    poster(art,dest/"one-way-feast-moon-poster.jpg")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("art", type=Path)
    p.add_argument("--media", type=Path, help="Also make the screen artwork and write a 4K poster here")
    args = p.parse_args()
    index(args.art, PROJECT/"web/src/moon.json")
    if args.media:
        pictures(args.art, PROJECT/"docs", args.media)
