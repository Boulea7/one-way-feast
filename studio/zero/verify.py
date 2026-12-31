"""Independently decode the 32-second release and inspect every frame and sample."""
from argparse import ArgumentParser
from fractions import Fraction
import json
import re
from pathlib import Path
from subprocess import check_output

import numpy as np
from PIL import Image
import pyloudnorm as pyln
from scipy.signal import resample_poly


def decode(path, *args):
    return check_output(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1',
                         '-filter_threads','1','-i',str(path),*args,'pipe:1'])


def captions(path, streams):
    assert len(streams) == 3

    def cues(text):
        return [(t1, t2, line) for t1,t2,line in re.findall(
            r'^(?:00:)?(\d\d:\d\d\.\d+) --> (?:00:)?(\d\d:\d\d\.\d+)[^\n]*\n([^\n]+)',text,re.M)]

    docs = Path(__file__).resolve().parents[2] / 'docs'
    for index, (language, name) in enumerate([('zho','zero.vtt'),('eng','zero.en.vtt'),('tha','zero.th.vtt')]):
        track = streams[index]
        assert track['codec_name']=='mov_text' and track['tags']['language']==language
        assert track['disposition']['default']==0 and float(track['duration'])==32
        actual = decode(path,'-map',f'0:s:{index}','-f','webvtt').decode()
        expected = (docs/name).read_text()
        assert len(cues(actual))==11 and cues(expected)==cues(actual), name


def hard_cuts(jumps):
    """Return 1-based incoming frames. A tracking shot can be faster than a map cut."""
    # Compare each transition with the local camera motion over 1/8 s on
    # either side. A hard edit is an isolated jump in RGB levels.
    # A one-frame flash can introduce two more such discontinuities.
    around = np.lib.stride_tricks.sliding_window_view(np.pad(jumps, 3, mode="edge"), 7)
    baseline = np.median(around[:, [0, 1, 2, 4, 5, 6]], axis=1)
    return (np.flatnonzero(jumps - baseline > 18) + 2).tolist()


def check(path, width, proof=None):
    probe = json.loads(check_output(['ffprobe','-v','error','-print_format','json',
                                    '-show_streams','-show_format',str(path)]))
    video, sound, *subtitles = probe['streams']
    if width==3840:
        captions(path, subtitles)
    else:
        assert not subtitles  # The browser uses the three original WebVTT files.
    # The player must be able to start before downloading the full file.
    with path.open('rb') as stream:
        head = stream.read(1024*1024)
    assert 0 < head.index(b'moov') < head.index(b'mdat'), 'faststart'
    assert (video['width'], video['height']) == (width, width * 9 // 16)
    assert video['codec_name'] == 'h264' and video['pix_fmt'] == 'yuv420p'
    assert video['color_space'] == video['color_transfer'] == video['color_primaries'] == 'bt709'
    assert Fraction(video['avg_frame_rate']) == Fraction(video['r_frame_rate']) == 24
    assert int(video['nb_frames']) == 768
    assert sound['codec_name'] == 'aac' and sound['channels'] == 2 and sound['sample_rate'] == '48000'
    for stream in (video, sound, probe['format']):
        assert float(stream['start_time']) == 0 and float(stream['duration']) == 32, stream
    stamps = json.loads(check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','packet=pts,flags','-of','json',str(path)]))['packets']
    pts = sorted(int(p['pts']) * Fraction(video['time_base']) for p in stamps)
    assert pts == [Fraction(j,24) for j in range(768)]
    raw = decode(path,'-an','-vf','scale=256:144:flags=area','-pix_fmt','rgb24','-f','rawvideo')
    frames = np.frombuffer(raw, dtype='u1').reshape(768,144,256,3)
    assert frames.mean(axis=(1,2,3)).min() > 15 and frames.std(axis=(1,2,3)).min() > 6
    jumps = np.array([np.abs(a.astype('i2')-b).mean() for a,b in zip(frames,frames[1:])])
    assert jumps.min() > 0, 'Frozen picture'
    # Compare composition across the two tracked edits at low spatial
    # frequency. The change in scale moves the edges of each striped awning.
    matched = [193,481]
    for i in matched:
        before, after = (np.asarray(Image.fromarray(frame).resize((32,18),Image.Resampling.BOX),
                                     dtype='f4').ravel() for frame in frames[i-2:i])
        correlation = np.corrcoef(before, after)[0,1]
        assert correlation > .90, ('Review tracking match',i,correlation)
        print(f'Match {i} · shot correlation {correlation:.3f}')
    cuts = [i for i in hard_cuts(jumps) if i not in matched]
    assert cuts == [97,145,289,361,421,553,673], ('Check for a damaged frame or a missed edit',cuts)
    keys = sorted(int(p['pts'])*Fraction(video['time_base']) for p in stamps if 'K' in p['flags'])
    assert {0,4,6,8,12,15,Fraction(35,2),20,23,28}.issubset(keys), keys
    if proof:
        samples = [0,15,39,65,90,106,127,157,178,212,236,274,302,351,377,409,
                   452,478,512,543,559,589,607,638,661,672,691,709,732,767]
        sheet = Image.new('RGB',(6*256,5*144))
        for i,index in enumerate(samples):
            sheet.paste(Image.fromarray(frames[index]),(256*(i%6),144*(i//6)))
        sheet.save(proof)
    audio = np.frombuffer(decode(path,'-vn','-f','f32le'), dtype='<f4').reshape(-1,2)
    # AAC can pad its last packet. Measure only the edit-list duration.
    assert 32*48000 <= len(audio) < 32*48000 + 1024
    audio = audio[:32*48000]
    assert np.isfinite(audio).all() and audio.reshape(32,48000,2).std(axis=1).min() > 1e-4
    loudness = pyln.Meter(48000).integrated_loudness(audio.copy())
    peak = 20 * np.log10(np.max(np.abs(resample_poly(audio,4,1,axis=0))))
    assert -17.1 <= loudness <= -15.5 and peak <= -1.0
    print(f'{path.name}: 768 frames, 32.000 s, {width} px, {loudness:.2f} LUFS, {peak:.2f} dBTP, '
          f'minimum mean frame difference {jumps.min():.3f}, hard cuts at '
          f'{cuts}')


if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--web',action='store_true')
    ap.add_argument('--proof',type=Path)
    arg = ap.parse_args()
    check(arg.file,1920 if arg.web else 3840,arg.proof)
