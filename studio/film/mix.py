"""Rebuild the picture-locked 48 kHz stereo narration and music/effects masters."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

ROOT=Path(__file__).resolve().parent
SR=48000
N=SR*84
METER=pyln.Meter(SR)


def amplitude(db):
    return 10**(db/20)


def lufs(x):
    return METER.integrated_loudness(x)


def measure_peak(x):
    return max(np.max(np.abs(signal.resample_poly(c,4,1))) for c in x.T)


@lru_cache(10)
def raw(path):
    a,fs=sf.read(path)
    if fs!=24000 or a.ndim!=1:
        raise ValueError("Expect 24 kHz mono source")
    return a


def take(path,start,end,tempo):
    x=raw(path)
    if len(x)/24000<end:
        raise ValueError(f"Check the take sheet for {path}")
    x=x[round(start*24000):round(end*24000)].copy()
    # Preserve consonant transients but cut the room tone between adjacent takes.
    x[:96]*=np.sin(np.linspace(0,math.pi/2,96))**2
    x[-600:]*=np.sin(np.linspace(math.pi/2,0,600))**2
    if tempo!=1.0:
        cmd=["ffmpeg","-v","error","-threads","1","-filter_threads","1",
             "-f","f32le","-ar","24000","-ac","1","-i","pipe:0",
             "-af",f"atempo={tempo}","-f","f32le","pipe:1"]
        # Avoid simultaneous blocking writes to the two audio pipes on macOS.
        with tempfile.TemporaryFile() as pcm:
            pcm.write(x.astype("<f4").tobytes())
            pcm.seek(0)
            x=np.frombuffer(subprocess.check_output(cmd,stdin=pcm,timeout=60),dtype="<f4")
    return signal.resample_poly(x,2,1)


def rms(x,window):
    return np.sqrt(np.maximum(0,uniform_filter1d(x*x,round(window*SR)))+1e-10)


def dialogue(art,voice,*,samples=N,takes=ROOT/"takes.json"):
    result=np.zeros(samples)
    for i,dest,start,end,speed in json.loads(takes.read_text()):
        clip=take(art/"voice"/voice/f"vo-{i:02d}.wav",start,end,speed)
        clip=signal.sosfilt(signal.butter(2,76,fs=SR,btype="highpass",output="sos"),clip)
        clip*=amplitude(-19-lufs(clip))
        # A narrow, level-dependent reduction of isolated sibilants.
        hiss=signal.sosfilt(signal.butter(2,6150,fs=SR,btype="highpass",output="sos"),clip)
        excess=np.clip((rms(hiss,.008)-.024)*5.5,0,.36)
        clip-=hiss*uniform_filter1d(excess,480)
        reduction=np.clip(20*np.log10(rms(clip,.052))+20,0,10)*.51
        clip*=amplitude(-uniform_filter1d(reduction,2400))
        clip*=amplitude(-16.85-lufs(clip))
        j=round(dest*SR)
        result[j:j+len(clip)]+=clip
        print(f"take {i}  {dest:5.2f}–{dest+len(clip)/SR:5.2f}  speed {speed:.2f}",flush=True)
    return result


def peak_limit(x,headroom=-1.8):
    # The same smooth gain on both channels keeps the stereo image stable.
    local=maximum_filter1d(np.max(np.abs(x),axis=1),size=round(.038*SR))
    reduction=np.minimum(1,amplitude(headroom)/(1e-10+local))
    gain=uniform_filter1d(reduction,size=round(.032*SR))
    return x*gain[:,None]


def master(folder,name,tracks,target=-15.6):
    x=tracks*amplitude(target-lufs(tracks))
    x=peak_limit(x)
    x*=amplitude(min(1.2,target-lufs(x)))
    peak=measure_peak(x)
    if peak>amplitude(-1.38):
        x*=amplitude(-1.38)/peak
        peak=measure_peak(x)
    print(f"{name}   {lufs(x):.2f} LUFS   {20*np.log10(peak):.2f} dBTP",flush=True)
    sf.write(folder/(name+".wav"),x,SR,subtype="PCM_24")


def mix(art,voice,*,seconds=84,takes=ROOT/"takes.json",music_folder="music"):
    samples=SR*seconds
    out=art/"edit"
    out.mkdir(exist_ok=True,parents=True)
    music,fs=sf.read(art/music_folder/"score.wav")
    foley,fx=sf.read(art/music_folder/"foley.wav")
    if music.shape!=foley.shape or music.shape!=(samples,2) or fs!=SR or fx!=SR:
        raise ValueError(f"Expected {seconds} seconds of stereo sound at 48 kHz.")
    vo=dialogue(art,voice,samples=samples,takes=takes)
    # Avoid a time-dependent PEAK timestamp in the float WAV header.
    wavfile.write(out/"narration.wav",SR,vo.astype("<f4"))
    # Pre-roll the sidechain into a phrase. Allow the tune to surface in longer gaps.
    envelope=maximum_filter1d(np.clip(rms(vo,.066)*29,0,1),size=round(.39*SR))
    envelope=uniform_filter1d(envelope,size=round(.34*SR))
    envelope=uniform_filter1d(envelope,size=round(.26*SR))
    dip=amplitude(-3.2-6.2*envelope)
    mid=music.mean(axis=1)
    voice_band=signal.sosfilt(signal.butter(2,[460,3700],btype="bandpass",fs=SR,output="sos"),mid)
    scored=music-(.15*envelope*voice_band)[:,None]
    sound=vo[:,None]/math.sqrt(2)+scored*dip[:,None]+foley*amplitude(-1.4*envelope)[:,None]
    master(out,"mandarin",sound)
    master(out,"instrumental",music+foley)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--art",type=Path,default=Path.home()/".cache/one-way-feast/art")
    p.add_argument("--voice",default="selected")
    a=p.parse_args()
    mix(a.art,a.voice)
