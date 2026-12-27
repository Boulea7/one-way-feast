"""Record Postmarked Moon locally or mix previously selected voice takes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "film"))
SCRIPT = json.loads((HERE / "lines.json").read_text(encoding="utf8"))
TAKE_ENDS = [2,3,5,6,8,9,10,12,13,15,16,17,18,20,22,23,24,25,26,27,28,30,32,33,34,35,36,37,39,40,41,42,43]
GROUPS = dict(enumerate(zip([0, *TAKE_ENDS[:-1]], TAKE_ENDS), 1))
assert len(SCRIPT) == TAKE_ENDS[-1]
assert all(a < b for a, b in GROUPS.values())
assert all(a[0] < a[1] <= b[0] for a, b in zip(SCRIPT, SCRIPT[1:]))


def record(model_dir, dest, targets, seed, replace):
    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load_model
    import soundfile as sf
    from speak import STYLE

    dest.mkdir(exist_ok=True, parents=True)
    model = load_model(str(model_dir.resolve()))
    failed = []
    for number, (first, last) in GROUPS.items():
        if targets and number not in targets:
            continue
        lines = SCRIPT[first:last]
        text = "".join(line[2] for line in lines)
        goal = lines[-1][1] - lines[0][0]
        path = dest / f"vo-{number:02d}.wav"
        receipt = path.with_suffix(".json")
        if path.exists() and not replace:
            note = json.loads(receipt.read_text())
            if (note["text"] != text or note["sha256"] != hashlib.sha256(path.read_bytes()).hexdigest()):
                raise ValueError(f"Review the existing take for {text} and use --replace if desired")
            continue
        for trial in dict.fromkeys([seed or lines[0][3], 104, 110, 121, 113]):
            mx.random.seed(trial)
            # Record a throwaway tail after the stop so it can be cut cleanly.
            result, = list(model.generate_custom_voice(
                text=text + "  好。", speaker="Serena", language="Chinese", instruct=STYLE,
                max_tokens=196, temperature=.5, top_p=.84))
            audio = np.asarray(result.audio)
            rate = model.sample_rate
            sec = len(audio) / rate
            print(f"{number:02d} | {trial} | {sec:.3f} / {goal:.3f} | {text}", flush=True)
            if .46 < sec < min(15, goal*1.63+2) and np.isfinite(audio).all() and abs(audio).max() > .006:
                gain = min(1.,.95/abs(audio).max())
                sf.write(path, audio*gain, rate, subtype="PCM_24")
                trace = dict(n=number, text=text, seed=trial, rate=rate, seconds=sec, span=goal,
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                receipt.write_text(json.dumps(trace, ensure_ascii=False, indent=2)+"\n")
                break
        else:
            failed.append(number)
    if failed:
        raise RuntimeError(f"Audition other seeds for takes {failed}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task", choices=("record", "mix", "plan"))
    cli.add_argument("folder", type=Path)
    cli.add_argument("--model", type=Path)
    cli.add_argument("--voice", default="selected")
    cli.add_argument("--take", nargs="+", type=int, choices=GROUPS.keys())
    cli.add_argument("--seed", type=int)
    cli.add_argument("--replace", action="store_true")
    args = cli.parse_args()
    if args.task == "record":
        if not args.model:
            cli.error("Supply the path to a local Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit model.")
        if args.replace and not args.take:
            cli.error("Specify the takes to replace.")
        record(args.model, args.folder/"voice"/args.voice, args.take, args.seed, args.replace)
    elif args.task == "plan":
        for i,(a,b) in GROUPS.items():
            print(i, f"{SCRIPT[a][0]:6.2f}–{SCRIPT[b-1][1]:6.2f}", "".join(c[2] for c in SCRIPT[a:b]))
    else:
        from mix import mix
        takes = HERE / "takes.json"
        sheet = json.loads(takes.read_text(encoding="utf8"))
        if set(row[0] for row in sheet) != set(GROUPS):
            raise ValueError("A voice take is missing or duplicated")
        for a, b in zip(sheet, sheet[1:]+[[0,180]]):
            i, dest, start, end, speed = a
            if not (dest+(end-start)/speed <= b[1]+.012 and 0<=start<end and .82<=speed<=1.22):
                raise ValueError(f"Check voice entry {i}")
        mix(args.folder, args.voice, seconds=180, takes=takes, music_folder="audio")


if __name__ == "__main__":
    main()
