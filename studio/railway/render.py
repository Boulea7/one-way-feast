"""Render the switch film's Blender chapters in resumable batches."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio.riopreto.render import render

SHOTS = {'nighttrain': 384, 'switchmap': 336, 'signalbox': 768, 'mileage': 240, 'iquitos': 384}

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
        render(args.art.resolve(),name,args,SHOTS)
