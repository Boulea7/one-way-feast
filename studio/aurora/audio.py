"""Record or mix the 104-second chapter using the original film's voice and mastering."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'film'))
RECORDINGS = [
    (1,2),(3,3),(4,5),(6,7),(8,8),(9,10),(11,11),(12,12),
    (13,13),(14,14),(15,16),(17,17),(18,18),(19,20),(21,22),(23,24)
]


def record(model_path, dest, targets):
    """Audition short lines without a failed take discarding the rest of the session."""
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    import numpy as np
    import soundfile as sf
    from speak import STYLE
    dest.mkdir(parents=True, exist_ok=True)
    model = load_model(str(model_path.resolve()))
    script = json.loads((HERE/'lines.json').read_text())
    failed = []
    for i, (first, last) in enumerate(RECORDINGS, 1):
        if targets and i not in targets:
            continue
        text = ''.join(r[2] for r in script[first-1:last])
        span = script[last-1][1] - script[first-1][0]
        for seed in dict.fromkeys([script[first-1][3],110,104,121,113]):
            mx.random.seed(seed)
            result, = list(model.generate_custom_voice(
                text=text+"  好。", speaker="Serena", language="Chinese", instruct=STYLE,
                max_tokens=195, temperature=.5, top_p=.84))
            audio = np.asarray(result.audio)
            sec = len(audio)/model.sample_rate
            print(i,seed,text,f'{sec:.3f} / {span:.3f}',flush=True)
            if .4 < sec < min(15,span*1.62+2) and np.isfinite(audio).all():
                gain = min(1.,.951/max(1e-5,abs(audio).max()))
                sf.write(dest/f'vo-{i:02d}.wav',audio*gain,model.sample_rate,subtype='PCM_24')
                break
        else:
            failed.append(i)
    if failed:
        raise RuntimeError(f'Review the text or voices for {failed}')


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
        record(args.model,args.folder/'voice'/args.voice,args.lines)
    else:
        from mix import mix
        mix(args.folder,args.voice,seconds=104,takes=HERE/'takes.json',music_folder='audio')


if __name__=='__main__':
    main()
