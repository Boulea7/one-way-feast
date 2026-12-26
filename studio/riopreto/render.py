"""Render the portable 3D scenes for the Brazil short. A frame batch can be resumed."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

SHOTS={'receipt':144,'brazilmap':288,'mall':288,'ledger':192,'compass':144}


def verify(p):
    if not p.exists():
        return False
    try:
        with Image.open(p) as f:
            if f.size!=(3840,2160) or f.format!='PNG':
                return False
            f.verify()
    except (ValueError,SyntaxError,OSError):
        return False
    return True


def render(art,key,args,shots=SHOTS):
    root=art/key
    blend=root/'shot.blend'
    directory=root/'frames'
    directory.mkdir(parents=True,exist_ok=True)
    sha=hashlib.sha256(blend.read_bytes()).hexdigest()
    record=directory/'source.json'
    if record.exists() and json.loads(record.read_text())['sha256']!=sha:
        raise ValueError('The scene changed. Render it in a fresh directory.')
    if not record.exists():
        if any(directory.glob('shot_*.png')):
            raise ValueError('Output directory contains frames from an unknown source')
        record.write_text(json.dumps(dict(sha256=sha,frames=shots[key]))+'\n')
    def path(i):
        return directory/f'shot_{i:04d}.png'
    for first in range(1,shots[key]+1,args.batch):
        last=min(first+args.batch-1,shots[key])
        frames=list(range(first,last+1))
        missing = [i for i in frames if not verify(path(i))]
        if not missing:
            print(key,'checked through',last,flush=True)
            continue
        if args.check:
            raise ValueError(f'Incomplete {key} {first}..{last}')
        # A stopped Blender process may already have saved most of the batch.
        first, last = missing[0], missing[-1]
        cmd=['blender','-b','--factory-startup','--disable-autoexec',str(blend),'-t',str(args.threads),
             '--python-exit-code','1','-o',str(directory/'shot_####'),'-F','PNG','-s',str(first),'-e',str(last),'-a']
        if args.queue:
            cmd=[sys.executable,str(args.queue)]+cmd
        subprocess.run(cmd,check=True)
        if not all(verify(path(i)) for i in frames):
            raise ValueError(f'Check frame dimensions and format for {key} {first}..{last}')
        print(key,'completed through',last,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('art',type=Path)
    cli.add_argument('--shot',choices=tuple(SHOTS)+('all',),default='all')
    cli.add_argument('--threads',type=int,default=3)
    cli.add_argument('--queue',type=Path,help='Optional local Python wrapper that serializes access to the GPU')
    cli.add_argument('--batch',type=int,default=24)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    if min(args.threads,args.batch)<1:
        cli.error('Use positive thread and batch counts')
    for name in (SHOTS if args.shot=='all' else [args.shot]):
        render(args.art.resolve(),name,args)
