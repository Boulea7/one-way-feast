"""Record or mix the 88-second chapter using the original film's voice and mastering."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'film'))
RECORDINGS = [(1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,13),(14,15),(16,16),(17,17),(18,19)]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('task',choices=['record','mix'])
    cli.add_argument('folder',type=Path)
    cli.add_argument('--model',type=Path)
    cli.add_argument('--voice',default='selected')
    cli.add_argument('--lines',nargs='+',type=int)
    args = cli.parse_args()
    if args.task == 'record':
        if not args.model:
            cli.error('Supply a local Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit directory.')
        from speak import render
        render(args.model,args.folder/'voice'/args.voice,args.lines,
               script_file=HERE/'lines.json',takes=RECORDINGS)
    else:
        from mix import mix
        mix(args.folder,args.voice,seconds=88,takes=HERE/'takes.json',music_folder='audio')


if __name__=='__main__':
    main()
