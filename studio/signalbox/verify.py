"""Verify the rendered geometry against the route; export 4K projection anchors."""
import argparse
from itertools import combinations, pairwise, product
import json
from math import cos, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parents[1]/"solver/path")]
from two_regions import check, ROOT
from motion import MAIN, LOOP, REST, PERIOD, LAST, RADIUS, END, beat, berths, pose, train
from clearance import bounds

parser = argparse.ArgumentParser()
parser.add_argument("--labels",type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
scene = bpy.context.scene
render = scene.render
W,H = render.resolution_x, render.resolution_y
assert bpy.app.background and bpy.data.filepath
assert (scene.frame_start,scene.frame_end,render.fps,render.fps_base) == (1,768,24,1)
assert (W,H,render.resolution_percentage) == (3840,2160,100)
assert render.filepath == "//frames/shot_"
assert not bpy.data.libraries and not [o for o in scene.objects if o.type == "FONT"]
assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
evidence = check(ROOT/"data")
states,blocks = evidence["states"],evidence["blocks"]
assert json.loads(scene["blocks"]) == {s:list(v) for s,v in blocks.items()}
assert json.loads(scene["states"]) == states
docks = [berths(s["paths"]) for s in states]
obj = scene.objects
tiles = {k:obj["Block "+k] for k in blocks}
arms = [obj["Handle "+str(i)] for i in range(2)]
assert [a["change"] for a in arms] == list(evidence["changes"])
for k,tile in tiles.items():
    assert (tile["first"],tile["last"]) == blocks[k]
    assert tile["count"] == tile["last"]-tile["first"]+1
    visible = {part.name for part in tile.children_recursive}
    assert k in visible and k.lower() in visible
    for part in tile.children_recursive:
        if part.type!="MESH":
            continue
        local = tile.matrix_world.inverted() @ part.matrix_world
        for p in part.bound_box:
            q = local @ Vector(p)
            assert all(abs(a) < b for a,b in zip(q,(.53,.54,.21))), (k,part.name,q)


def signal(material):
    return bpy.data.materials[material].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value


def reconstruct():
    """Read the order on the physical rails, including the actual turned faces."""
    paths=[]
    for y in (MAIN,LOOP):
        word = []
        for k,o in tiles.items():
            if abs(o.location.y-y) > .001:
                continue
            assert abs(o.location.z-REST)<.001
            assert abs(abs(cos(o.rotation_euler.y))-1)<.0001
            word.append((o.location.x,k if cos(o.rotation_euler.y)>0 else k.lower()))
        if word:
            paths.append("".join(ch for x,ch in sorted(word)))
    return paths


def check_edges(mask,paths):
    """Expand the eight rectangles and both unmodified tails independently."""
    n = states[0]["open_stops"]
    original = {(i,i+1) for i in range(1,n)}
    for bit,change in enumerate(evidence["changes"].values()):
        if mask & (1<<bit):
            original.difference_update(change["remove"])
            original.update(change["add"])
    drawn,sizes = set(),[]
    for j,word in enumerate(paths):
        sequence = []
        for ch in word:
            a,b = blocks[ch.upper()]
            sequence.extend(range(b,a-1,-1) if ch.islower() else range(a,b+1))
        if not j:
            sequence = [*range(1,blocks["A"][0]),*sequence,*range(blocks["H"][1]+1,n+1)]
        sizes.append(len(sequence))
        if j:
            sequence.append(sequence[0])
        drawn.update(tuple(sorted(p)) for p in pairwise(sequence))
    assert original == drawn and len(drawn)==n-1
    assert sizes == [states[mask]["open_stops"],*states[mask]["detached_cycles"]]
    print(f"mask {mask} · {paths} · {sizes} · {len(drawn):,} exact edges")


def close(a,b):
    return max(abs(x-y) for x,y in zip(a,b))<.0001


def gap_check(current,handles):
    boxes = {k:(p,bounds(p)) for k,p in current.items()}
    for n in handles:
        boxes["Switch "+n] = (handles[n],(.301,.301,.301))
    for a,b in combinations(boxes,2):
        p,r = boxes[a]
        q,s = boxes[b]
        gap = max(abs(x-y)-u-v for x,y,u,v in zip(p,q,r,s))
        assert gap>.018, (scene.frame_current,a,b,gap)


points = list(product((-.53,.53),(-.54,.54),(-.21,.21)))
frames,limits,trail = [],[],[]
previous = None
for frame in range(1,LAST+1):
    scene.frame_set(frame)
    stage, local = divmod(frame-1,PERIOD)
    local += 1
    settled = not stage or local>=104
    cam = scene.camera
    trail.append(cam.location.copy())
    perspective = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=W,y=H)
    project = perspective @ cam.matrix_world.inverted()

    def xy(world):
        v = project @ Vector((*world,1))
        assert v.w > 0
        return [round((1+v.x/v.w)*W/2,2),round((1-v.y/v.w)*H/2,2)]

    centres, rectangles, actual = {},{},{}
    for k,tile in tiles.items():
        p = (*tile.location,tile.rotation_euler.y)
        actual[k] = p
        assert close(p,pose(docks,k,frame)), (frame,k,p)
        centres[k] = xy(tile.matrix_world @ Vector((0,0,.195 if cos(p[3])>0 else -.195)))
        screen = [xy(tile.matrix_world @ Vector(pt)) for pt in points]
        xs,ys = zip(*screen)
        rectangles[k] = [min(xs),min(ys),max(xs),max(ys)]
        limits.extend(screen)
    switches = {name:tuple(obj["Switch "+str(i)].matrix_world.translation)
                for i,name in enumerate(evidence["changes"])}
    if stage and 20<=local<=85:
        # Blender linear keys are piecewise linear in position and angle. Test
        # quarter-frames between the actual saved samples, including the knobs.
        for subdivision in range(4):
            t = subdivision/4
            blend = {k:tuple(a+(b-a)*t for a,b in zip(v,actual[k])) for k,v in previous.items()}
            gap_check(blend,switches)
    previous = actual
    if settled:
        paths = reconstruct()
        assert paths == states[stage]["paths"], (frame,paths)
        if local==104:
            check_edges(stage,paths)
        for i,arm in enumerate(arms):
            active = bool(stage & (1<<i))
            assert (arm.rotation_euler.x<0)==active
            assert (signal("Relay "+str(i))>0) == active
        assert signal("Open route")>0
        assert (signal("Independent circuit")>0) == (len(paths)==2)
        assert (signal("Through route")>0) == (len(paths)==1)
    for track,tag in enumerate(("Through","Loop")):
        paths = states[stage]["paths"]
        x,y,gain = train(stage,track,paths,local)
        runner = obj["Signal "+tag]
        assert close(runner.location,(x,y,1.163) if gain else (0,0,-24))
        if track < len(paths):
            for j,ch in enumerate(paths[track]):
                if local == 104+beat(stage,track)*j:
                    k = ch.upper()
                    assert close((x,y),actual[k][:2]) and signal("Rim "+k)>5
    frames.append(dict(f=frame,mask=stage if settled else None,stage=stage,
                       main=paths[0] if settled else None,
                       loop=paths[1] if settled and len(paths)==2 else None,
                       tiles=centres,boxes=rectangles,switches={n:xy(p) for n,p in switches.items()},
                       loop_center=xy((0,LOOP-RADIUS,1.055)),signal=xy((0,LOOP-RADIUS,1.19)),
                       origin=xy((-END,MAIN,1.12)),destination=xy((END,MAIN,1.12)),
                       main_center=xy((0,MAIN,1.29))))
xs,ys = zip(*limits)
print(f"Projected bounds x {min(xs):.2f}–{max(xs):.2f}, y {min(ys):.2f}–{max(ys):.2f}")
assert min(xs) > .28*W and max(xs)<W and min(ys)>0 and max(ys)<.85*H
assert max((b-a).length for a,b in pairwise(trail))<.32
if args.labels:
    args.labels.write_text(json.dumps(dict(width=W,height=H,fps=24,origin="top-left",blocks=blocks,
                                          states=states,frames=frames),separators=(",",":"))+"\n")
print("All 768 frames OK.")
