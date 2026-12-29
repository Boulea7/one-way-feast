"""Independently decode the 16-second release and inspect every frame and sample."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path
from subprocess import check_output

import numpy as np
from PIL import Image
import pyloudnorm as pyln
from scipy.signal import resample_poly


def decode(path, *args):
    return check_output(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1',
                         '-filter_threads','1','-i',str(path),*args,'pipe:1'])


def check(path, width, proof=None):
    probe = json.loads(check_output(['ffprobe','-v','error','-print_format','json',
                                    '-show_streams','-show_format',str(path)]))
    video, sound = probe['streams']
    assert (video['width'], video['height']) == (width, width * 9 // 16)
    assert video['codec_name'] == 'h264' and video['pix_fmt'] == 'yuv420p'
    assert video['color_space'] == video['color_transfer'] == video['color_primaries'] == 'bt709'
    assert Fraction(video['avg_frame_rate']) == Fraction(video['r_frame_rate']) == 24
    assert int(video['nb_frames']) == 384
    assert sound['codec_name'] == 'aac' and sound['channels'] == 2 and sound['sample_rate'] == '48000'
    for stream in (video, sound, probe['format']):
        assert float(stream['start_time']) == 0 and float(stream['duration']) == 16, stream
    stamps = json.loads(check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','packet=pts','-of','json',str(path)]))['packets']
    pts = sorted(int(p['pts']) * Fraction(video['time_base']) for p in stamps)
    assert pts == [Fraction(j,24) for j in range(384)]
    raw = decode(path,'-an','-vf','scale=256:144:flags=area','-pix_fmt','rgb24','-f','rawvideo')
    frames = np.frombuffer(raw, dtype='u1').reshape(384,144,256,3)
    assert frames.mean(axis=(1,2,3)).min() > 15 and frames.std(axis=(1,2,3)).min() > 6
    jumps = np.array([np.abs(a.astype('i2')-b).mean() for a,b in zip(frames,frames[1:])])
    assert jumps.min() > 0
    if proof:
        samples = [0,18,32,48,66,77,78,101,120,144,164,191,192,204,218,239,262,287,288,300,318,333,359,383]
        sheet = Image.new('RGB',(6*256,4*144))
        for i,index in enumerate(samples):
            sheet.paste(Image.fromarray(frames[index]),(256*(i%6),144*(i//6)))
        sheet.save(proof)
    audio = np.frombuffer(decode(path,'-vn','-f','f32le'), dtype='<f4').reshape(-1,2)
    # AAC can pad its last packet. Measure only the edit-list duration.
    assert 16*48000 <= len(audio) < 16*48000 + 1024
    audio = audio[:16*48000]
    assert np.isfinite(audio).all() and audio.reshape(16,48000,2).std(axis=1).min() > 1e-4
    loudness = pyln.Meter(48000).integrated_loudness(audio.copy())
    peak = 20 * np.log10(np.max(np.abs(resample_poly(audio,4,1,axis=0))))
    assert -17.1 <= loudness <= -14.9 and peak <= -1.0
    print(f'{path.name}: 384 frames, 16.000 s, {width} px, {loudness:.2f} LUFS, {peak:.2f} dBTP, '
          f'minimum mean frame difference {jumps.min():.3f}, largest scene changes at '
          f'{(jumps.argsort()[-3:][::-1]+2).tolist()}')


if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--web',action='store_true')
    ap.add_argument('--proof',type=Path)
    arg = ap.parse_args()
    check(arg.file,1920 if arg.web else 3840,arg.proof)
