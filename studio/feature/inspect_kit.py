"""Open the archived sets offline in Blender without the rest of the studio kit."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import bpy


def inspect(path, cut):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    r = scene.render
    assert Path(bpy.data.filepath) == path
    assert (scene.frame_start, scene.frame_end) == (1, cut["length"])
    assert (r.fps, r.fps_base, r.resolution_x, r.resolution_y, r.resolution_percentage) == (24, 1, 3840, 2160, 100)
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
    assert all(p.startswith("//") for p in bpy.utils.blend_paths() if p)
    files = [im for im in bpy.data.images if im.source == "FILE"]
    for image in files:
        assert image.packed_file and image.packed_file.size > 0 and min(image.size) > 0, image.name
    first, last = cut["first"], cut["last"]
    for frame in sorted({first, last, *(m.frame for m in scene.timeline_markers
                                      if m.camera and first <= m.frame <= last)}):
        scene.frame_set(frame)
        assert scene.camera and scene.camera.type == "CAMERA", frame
    print(f'{cut["name"]}: {len(files)} packed images, offline frames {first}–{last}', flush=True)


if __name__ == "__main__":
    assert __debug__ and bpy.app.background and {"--disable-autoexec", "--offline-mode"} <= set(sys.argv)
    archive, plan = sys.argv[-2:]
    with ZipFile(archive) as z:
        for cut in json.loads(plan):
            # A relative path must not resolve accidentally to another archived asset.
            with TemporaryDirectory() as tmp:
                shot = Path(tmp).resolve() / "shot.blend"
                shot.write_bytes(z.read(cut["name"] + "/shot.blend"))
                inspect(shot, cut)
