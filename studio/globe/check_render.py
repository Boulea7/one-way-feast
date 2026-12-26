"""Check exported media, packed files and frame sequence, then hash the deliverables."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image, ImageChops

root = Path(sys.argv[1])
video_size = {'1080p': (1920, 1080), '4k': (3840, 2160)}[sys.argv[3] if len(sys.argv) > 3 else '1080p']
folders = [root, root / 'mcd', root / 'kfc'] if sys.argv[2] == 'all' else [root]
paths = []
private = re.compile(rb'/Users/|/Volumes/|/Applications/|/private/|/var/folders/|/home/|[A-Za-z]:\\Users\\')


def check_image(path, frame, size, title_area=False):
    with Image.open(path) as image:
        assert image.size == size and int(image.info['Frame']) == frame, path
        assert 'File' not in image.info and not private.search(str(image.info).encode()), path
        image.load()
        if title_area:
            left = image.crop((0, 0, int(.38 * image.width), image.height))
            warm = ImageChops.subtract(left.getchannel('R'), left.getchannel('B'))
            assert warm.getextrema()[1] < 80, f'Route in title area: {path}'
        return hashlib.sha256(image.tobytes()).digest()


for folder in folders:
    blend = folder / 'one-way-feast.blend'
    hero = folder / 'hero0174.png'
    raw = subprocess.check_output(['zstd', '-dc', blend])
    assert raw.startswith(b'BLENDER') and not private.search(raw), blend
    del raw
    check_image(hero, 174, (3840, 2160))
    paths.extend([blend, hero])

seen = set()
sequences = [(root / 'frames', 'atlas', 288)]
if len(folders) == 3 and video_size == (3840, 2160):
    sequences.extend((root / 'cuts' / key, 'shot', 96) for key in ['kfc', 'mcd', 'both'])
for folder, prefix, count in sequences:
    frames = sorted(folder.glob(f'{prefix}_*.png'))
    assert len(frames) == count, folder
    for index, path in enumerate(frames, 1):
        assert path.name == f'{prefix}_{index:04d}.png'
        digest = check_image(path, index, video_size, prefix == 'shot')
        assert digest not in seen, f'Repeated frame: {path}'
        seen.add(digest)
    paths.extend(frames)

video = root / 'orbit.mp4'
info = subprocess.check_output([
    'ffprobe', '-v', 'error', '-threads', '2', '-count_frames', '-show_streams',
    '-show_format', '-of', 'json', video,
])
assert not private.search(info.replace(str(video).encode(), b''))
stream, = json.loads(info)['streams']
assert (stream['codec_name'], stream['pix_fmt'], stream['color_space']) == ('h264', 'yuv420p', 'bt709')
assert (stream['width'], stream['height']) == video_size and stream['avg_frame_rate'] == '24/1'
assert int(stream['nb_read_frames']) == 288 and float(stream['duration']) == 12
paths.append(video)
with (root / 'SHA256SUMS').open('w', encoding='utf8') as output:
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        output.write(f'{digest}  {path.relative_to(root).as_posix()}\n')
print(f'Checked {len(folders)} scene(s) and 4K still(s), {len(seen)} unique frames and 12s of H.264.')
