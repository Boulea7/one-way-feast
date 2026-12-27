"""The feature spans twelve Blender sets. Render only frames that are on the timeline."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image

FPS, SECONDS = 24, 180
LENGTH = FPS * SECONDS
PROJECT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Cut:
    name: str
    start: int          # Seconds in the film
    end: int
    first: int = 1      # Blender frame number, 1-based
    source_length: int | None = None

    @property
    def count(self):
        return (self.end-self.start)*FPS

    @property
    def length(self):
        return self.source_length or self.count

    def frames(self):
        return range(self.first,self.first+self.count)


CUTS = (
    Cut("stamp",0,10),
    Cut("poptown",10,22),
    Cut("shore",22,34),
    Cut("bridges",34,44),
    Cut("origami",44,56),
    Cut("passage",56,100),
    Cut("brazilmap",100,108,97,288),
    Cut("mall",108,116,97,288),
    Cut("orrery",116,142),
    Cut("icefield",142,150,1,768),
    Cut("gauges",150,158),
    Cut("sundial",158,180),
)
SHOTS = {c.name:c for c in CUTS}
assert len(SHOTS)==len(CUTS)
assert CUTS[0].start==0 and CUTS[-1].end==SECONDS
assert all(a.end==b.start for a,b in zip(CUTS,CUTS[1:]))
assert all(1<=c.first<=c.first+c.count-1<=c.length for c in CUTS)
FRAMES = [(c.name,n) for c in CUTS for n in c.frames()]
assert len(FRAMES)==len(set(FRAMES))==LENGTH


def inspect(path):
    try:
        with Image.open(path) as f:
            if f.size!=(3840,2160) or f.mode!="RGB" or f.format!="PNG":
                return False
            f.verify()
    except (OSError,ValueError,SyntaxError):
        return False
    return True


def provenance(work,cut,check):
    """Respect the source manifest written by earlier films, even for a partial cut."""
    directory=work/"frames"
    record=directory/"source.json"
    blend=work/"shot.blend"
    sha=sha256(blend.read_bytes()).hexdigest()
    if record.exists():
        stored=json.loads(record.read_bytes())
        if stored["sha256"]!=sha or stored["frames"]!=cut.length:
            raise ValueError(f"Source changed. Use a fresh folder for {cut.name}.")
    elif any(directory.glob("shot_*.png")):
        # Bridges predates the source.json format. Preserve its frame provenance
        # as-is and verify that the exact scene shown in the first film is present.
        if cut.name!="bridges" or not (work/"labels.json").is_file():
            raise ValueError(f"Untracked frames in {work}")
    elif not check:
        directory.mkdir(parents=True,exist_ok=True)
        with record.open("x") as f:
            print(json.dumps({"sha256":sha,"frames":cut.length}),file=f)
    print(cut.name,sha,flush=True)
    return blend,directory


def render(art,cut,opt):
    blend,directory=provenance(art/cut.name,cut,opt.check)
    def image(n):
        return directory/f"shot_{n:04d}.png"
    first=max(cut.first,opt.begin)
    stop=min(cut.first+cut.count,opt.end+1)
    if first>=stop:
        raise ValueError("Nothing in the selected frame range")
    for start in range(first,stop,opt.batch):
        group=range(start,min(start+opt.batch,stop))
        todo=[n for n in group if not inspect(image(n))]
        if todo:
            if opt.check:
                raise ValueError(f"Missing or corrupt frame {image(todo[0])}")
            if shutil.disk_usage(directory).free<opt.reserve*2**30:
                raise RuntimeError("Disk reserve reached. Resume when space is available.")
            # List missing frames explicitly. A partially rendered batch should
            # never cause adjacent, intact frames to be rendered a second time.
            cmd=[opt.blender,"-b","--factory-startup","--offline-mode","--disable-autoexec",
                 str(blend),"-t",str(opt.threads),"--python-exit-code","1",
                 "-o",str(directory/"shot_####"),"-F","PNG","-f",",".join(map(str,todo))]
            if opt.queue:
                cmd=[sys.executable,"-B",str(opt.queue.resolve()),*cmd]
            subprocess.run(cmd,check=True)
            if not all(inspect(image(n)) for n in todo):
                raise RuntimeError(f"Invalid output. Inspect {cut.name}, {todo}.")
        print(cut.name,"checked through",group[-1],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("art",type=Path)
    parser.add_argument("--shot",choices=tuple(SHOTS)+("all",),default="all")
    parser.add_argument("--blender",default="blender")
    parser.add_argument("--threads",type=int,default=2)
    parser.add_argument("--batch",type=int,default=24)
    parser.add_argument("--begin",type=int,default=1)
    parser.add_argument("--end",type=int,default=LENGTH)
    parser.add_argument("--queue",type=Path,help="Optional serial wrapper such as studio/render_queue.py")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--reserve",type=float,default=12,help="Disk space to leave free, GiB")
    args=parser.parse_args()
    if min(args.threads,args.batch,args.begin)<1 or args.reserve<0 or args.begin>args.end:
        parser.error("Expected positive batch, threads and frame range and a nonnegative reserve")
    if args.shot=="all" and (args.begin!=1 or args.end!=LENGTH):
        parser.error("Use --shot NAME to specify a frame range")
    for cut in (CUTS if args.shot=="all" else (SHOTS[args.shot],)):
        render(args.art.resolve(),cut,args)
