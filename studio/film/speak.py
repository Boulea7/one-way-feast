"""Render the original Mandarin lines locally with a stock Qwen3-TTS voice."""
from pathlib import Path
import argparse
import json

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model
import soundfile as sf

ROOT = Path(__file__).resolve().parent
STYLE = "你在给一部旅行纪录片配旁白，声音温暖，清晰，自然，有故事感。标准普通话，像和好朋友聊天一样娓娓道来。节奏紧凑明快。"


TAKES = [(1,3),(4,6),(7,8),(9,10),(11,12),(13,15),(16,18)]


def render(model_dir, output, select, *, script_file=ROOT/"lines.json", takes=TAKES):
    output.mkdir(parents=True, exist_ok=True)
    model = load_model(str(model_dir.resolve()))
    script = json.loads(script_file.read_text())
    for line_no,(first,last) in enumerate(takes,1):
        start, end = script[first-1][0],script[last-1][1]
        text = "".join(line[2] for line in script[first-1:last])
        seed = script[first-1][3]
        if select and line_no not in select:
            continue
        mx.random.seed(seed)
        result, = list(model.generate_custom_voice(
            text=text+"  好。", speaker="Serena", language="Chinese", instruct=STYLE,
            max_tokens=315, temperature=.5, top_p=.84))
        audio = np.asarray(result.audio)
        seconds = len(audio)/model.sample_rate
        print(line_no, text, f"{seconds:.3f} / {end-start:.3f}  ratio {seconds/(end-start):.3f}", flush=True)
        if not .35 < seconds < 25 or not np.isfinite(audio).all():
            raise ValueError("Review generated take")
        gain = min(1.0, .951 / max(1e-5, abs(audio).max()))
        sf.write(output/f"vo-{line_no:02d}.wav", audio*gain, model.sample_rate, subtype="PCM_24")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--lines",nargs="+",type=int)
    args=cli.parse_args()
    render(args.model,args.output,args.lines)
