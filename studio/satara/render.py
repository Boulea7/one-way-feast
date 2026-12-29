"""Open the saved master with -b, then -P render.py -- DEST WIDTH SAMPLES FRAMES [METAL].
FRAMES = comma-separated stills (1,99,270) or inclusive interval (1-480).
"""
import bpy
from pathlib import Path
import os
import shutil
import sys
import time

s = bpy.context.scene
target, width, samples, frames, *more = sys.argv[sys.argv.index('--')+1:]
out = Path(target).resolve()
out.mkdir(parents=True,exist_ok=True)
start = time.monotonic()
if more and more[0] != 'CPU':
    dev = more[0]
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = dev
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == dev
    assert any(d.use and d.type == dev for d in prefs.devices)
    s.cycles.device = 'GPU'
    s.cycles.denoising_use_gpu = True
    # At UHD keep the 4k image in one pass on the export workstation.
    s.cycles.use_auto_tile = False
else:
    s.cycles.device = 'CPU'
assert not bpy.data.libraries and not bpy.utils.blend_paths()
assert not any(im.filepath and not im.packed_file for im in bpy.data.images)
print('Local sources only.', len(bpy.data.objects),'objects', s.cycles.device,flush=True)
s.render.resolution_x, s.render.resolution_y = int(width), int(width)*9//16
s.cycles.samples = int(samples)
s.render.use_persistent_data = True
s.render.image_settings.compression = 25
s.render.threads = 3 if s.cycles.device == 'GPU' else 2
s.render.image_settings.color_depth = '8'
s.render.use_file_extension = False
if '-' in frames:
    a,b = map(int, frames.split('-'))
    todo = range(a,b+1)
else:
    todo = list(map(int,frames.split(',')))
for frame in todo:
    assert 1 <= frame <= 480
    fn = out/f'{frame:04d}.png'
    if fn.exists():
        continue
    if shutil.disk_usage(out).free < int(os.getenv('FEAST_FREE_GB', 0)) * 1024**3:
        raise RuntimeError('Output drive reached configured free space floor')
    t = time.monotonic()
    s.frame_set(frame)
    part = fn.with_suffix('.part.png')
    s.render.filepath = str(part)
    bpy.ops.render.render(write_still=True)
    os.replace(part,fn)
    print(f'FRAME {frame:4}: {time.monotonic()-t:5.2f}s total {time.monotonic()-start:.1f}s',flush=True)
