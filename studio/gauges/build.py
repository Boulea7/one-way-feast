"""Three mechanical comparators for From Zero Metres to the Moon. Blender 5.3."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"stamp")]
from motion import (APERTURE, BRANDS, CUES, FPS, LAST, PLATE, PERCENT, PREVIEW, TOOTH, X, Z,
                    camera, certificate, checked, drum, labels, travel)
from tools3d import (AXLE, FRONT, TOP, area, ball, disc, layer, material, mesh, node,
                     noise, part, plate, principled, rgb, screw, text, torus, turned)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("art_root", type=Path)
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--scale", type=int, default=25)
parser.add_argument("--samples", type=int, default=6)
source = parser.add_mutually_exclusive_group()
source.add_argument("--gaps", type=float, nargs=3, metavar=("K", "M", "BOTH"))
source.add_argument("--bounds", type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
if bpy.data.filepath or not bpy.app.background or "--factory-startup" not in sys.argv:
    parser.error("Start a new background Blender instance with --factory-startup.")
root = args.art_root.resolve()
out = root/"gauges"
if args.preview:
    if not (1 <= args.scale <= 100 and 1 <= args.samples <= 64 and
            all(1 <= n <= LAST for n in args.preview)):
        parser.error("Check preview frames, scale and samples.")
elif (out/"shot.blend").exists():
    raise FileExistsError("Choose a new art root with the two stamp fonts.")
if args.gaps:
    gaps, origin = checked(args.gaps), "editor"
elif args.preview and not args.bounds:
    gaps, origin = PREVIEW, "study"
else:
    gaps = certificate(args.bounds or HERE.parents[1]/"data/revised/bounds.json")
    origin = "certificate"
print("Gauges •", origin, dict(zip(BRANDS, gaps)))
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "A little light remains"
scene.frame_start, scene.frame_end = 1, LAST
scene["gap_percent"] = list(gaps)
scene["source"] = origin
scene["point_scale"] = PERCENT
scene["definition"] = "Percentage cap on 100*(U-L)/L. L <= optimum <= U. K, M, both."
render = scene.render
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage, render.fps, render.fps_base = 100, FPS, 1
render.engine, render.filepath = "BLENDER_EEVEE", "//frames/shot_"
render.image_settings.file_format, render.image_settings.color_mode = "PNG", "RGB"
render.image_settings.color_depth, render.image_settings.compression = "8", 16
render.threads_mode, render.threads = "FIXED", 2
render.use_motion_blur, render.motion_blur_shutter = True, .27
ee = scene.eevee
ee.taa_render_samples, ee.shadow_pool_size = 18, "1536"
ee.shadow_ray_count, ee.shadow_step_count, ee.motion_blur_steps = 2, 8, 1
ee.use_fast_gi, ee.fast_gi_method = True, "AMBIENT_OCCLUSION_ONLY"
ee.fast_gi_distance, ee.fast_gi_ray_count = .37, 2
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.exposure = -.48
scene.world = bpy.data.worlds.new("Teal skylight")
scene.world.color = (.116, .132, .17)
for f, cue in CUES.items():
    scene.timeline_markers.new(cue, frame=f)
sans = bpy.data.fonts.load(str(root/"stamp/grotesk.ttf"))
mono = bpy.data.fonts.load(str(root/"stamp/plex.ttf"))
frames = range(1, LAST+1)

# Side-lit metal, high-fired enamel, optical black and opalescent glass.
brass = material("Champagne • brass", "f3b959", .239, .82, .19, 119, ratio=(1, .18, .85))
edge = material("Gilt • burnished", "ffdb8e", .154, .86, .24)
copper = material("Bronze • oiled", "b1632d", .292, .78, .17, 123)
bronze = material("Aged bronze", "5b2c1f", .32, .66, .17, 93)
silver = material("Palladium", "e1e4ea", .194, .87, .148, 162)
blued = material("Blued steel", "263344", .275, .62, .13, 128)
black = material("Optical black", "13161d", .52, .08, grain=111)
ruby = material("Ruby • enamel", "e4002b", .216, .105, .44, 148)
yellow = material("Sun • enamel", "ffbc0d", .227, .09, .45, 144)
red = material("Vermilion • lacquer", "db0007", .264, .22, .46, 118)
wine = material("Burgundy • lacquer", "650e20", .296, .21, .42, 110)
shade = material("Bakelite • oxblood", "300f19", .307, .16, .31, 96)
deep = material("Midnight • dial", "182836", .335, .14, .135, 122)
ivory = material("Ivory • dial", "fff7e6", .29, .058, .24, 110)
ivory_text = material("Ivory type", "fff0cf", .31, light=.19)
teal = material("Petrol • enamel", "0a4950", .25, .27, .32, 84)
lamp = material("Opal • sight slit", "ffbc49", .403, light=2.48)
filament = material("Filament", "ffe3a0", .362, light=3.15)


def ring(parent, name, mat, inner, outer, z, depth, b=.015):
    """Chamfered annulus with open centre and a flat turned face."""
    t, u, v, w = inner, outer, z-depth/2, z+depth/2
    b = min(b, depth*.41, (u-t)*.29)
    section = [(t, v+b), (t+b, v), (u-b, v), (u, v+b), (u, w-b),
               (u-.3*b, w-.3*b), (u-b, w), (u-b*1.4, w), (t+b*1.4, w),
               (t+b, w), (t, w-b), (t, v+b)]
    return turned(name, mat, TOP, section, parent=parent, segments=160 if outer > 1 else 64)


def cog(parent, key, side):
    """The wheel is open between spokes. Teeth alternate with the pitch of the rack."""
    wheel = part(key, (side*1.11, side*.46, .228), parent=parent)
    # Crown, flank, root, flank. Build one solid ring of 16 teeth.
    verts, faces = [], []
    outline = [(0, .330), (.145, .330), (.34, .262), (.66, .262), (.855, .330)]
    for j in range(16):
        for phase, radius in outline:
            t = tau*(j+phase)/16
            for r, z in ((.211, -.045), (radius-.006, -.045), (radius, -.039),
                         (radius, .039), (radius-.006, .045), (.211, .045)):
                verts.append((r*cos(t), r*sin(t), z))
    for k in range(0, len(verts), 6):
        nxt = (k+6) % len(verts)
        for j in range(6):
            q = (j+1) % 6
            faces.append((k+j, nxt+j, nxt+q, k+q))
    mesh("Sixteen cut teeth", brass, verts, faces, parent=wheel)
    torus("Milled lip", edge, (0, 0, .045), .226, .009, parent=wheel, segments=56)
    for j in range(5):
        a = j*tau/5
        plate("Radial bridge", brass, (.136*cos(a), .136*sin(a), -.002),
              (.18, .048, .067), .018, .011, (0, 0, a), wheel)
    disc("Collet", copper, TOP, .09, .108, parent=wheel)
    torus("Pivot rim", edge, (0, 0, .054), .076, .009, parent=wheel, segments=44)
    screw(silver, blued, (0, 0, .065), .054, .7*side, wheel)
    disc("Bearing", bronze, (side*1.11, side*.46, .126), .113, .125, parent=parent)
    return wheel


def enamel(parent, x, y, size, square):
    """A fired square with three flush stripes, or a sun disc on a gilt mount."""
    if square:
        plate("Square • border", edge, (x, y, .395), (size+.057, size+.057, .087),
              size*.20, .024, parent=parent)
        plate("Square • ruby", ruby, (x, y, .446), (size, size, .062),
              size*.164, .022, parent=parent)
        for i in (-1, 0, 1):
            plate("Ivory stripe", ivory, (x+i*.247*size, y, .478),
                  (.123*size, size*.794, .009), .009, .003, parent=parent)
    else:
        disc("Sun • mount", edge, (x, y, .395), size*.5+.03, .087, .023, parent=parent)
        disc("Sun • marigold", yellow, (x, y, .446), size*.5, .065, .025, parent=parent)
        torus("Coin edge", brass, (x, y, .477), .411*size, .009, parent=parent)


def jaw(parent, i, side):
    label = BRANDS[i]+(" • Upper" if side > 0 else " • Lower")
    ob = part(label, parent=parent)
    pinion = cog(parent, label+" • Pinion", side)
    home = .46-APERTURE[side > 0]
    plate("Rack • shank", copper, (.749*side, .28*side, .225), (.058, 1.025, .076),
          .019, .009, parent=ob)
    for tooth in range(-1, 6):
        d = home+(tooth+.5)*TOOTH
        plate("Cut rack", brass, (.806*side, side*d, .228), (.077, .046, .068),
              .007, .006, parent=ob)
    plate("Slide", blued, (0, side*.430, .208), (1.438, .84, .137),
          .102, .028, parent=ob)
    plate("Cast frame", brass, (0, side*.443, .30), (1.435, .851, .109),
          .12, .027, parent=ob)
    plate("Enamelled jaw", (wine, shade, wine)[i] if side > 0 else ivory,
          (0, side*.447, .354), (1.346, .735, .043), .087, .014, parent=ob)
    plate(label+" • Face", silver, (0, side*.048, .332), (1.50, .096, .226),
          .024, .015, parent=ob)
    plate("Honed contact edge", edge, (0, side*.051, .445), (1.44, .032, .009),
          .012, .003, parent=ob)
    for s in (-1, 1):
        disc("Pushrod", silver, (.397*s, side*1.011, .219), .062, .451, .009,
             FRONT, ob)
        for t in (.888, .948):
            disc("Gland", brass, (.397*s, side*t, .219), .095, .056, .008, FRONT, ob)
    if side > 0:
        if i == 2:
            enamel(ob, -.300, .455, .46, True)
            enamel(ob, .300, .455, .482, False)
        else:
            enamel(ob, 0, .451, .55 if i == 0 else .596, i == 0)
            for s in (-1, 1):
                for j in range(-1, 2):
                    plate("Gold leaf", brass, (.484*s, .45+j*.071, .377),
                          (.199-.057*abs(j), .021, .009), .009, .003, parent=ob)
    else:
        # Ascending chevrons are part of the mechanical lower stop.
        for y in (-.344, -.505):
            for s in (-1, 1):
                plate("Chevron", deep, (s*.108, y-.054, .379), (.272, .061, .014),
                      .029, .005, (0, 0, -.51*s), ob)
        for s in (-1, 1):
            screw(brass, bronze, (s*.496, -.442, .383), .063, s*.56, ob)
    for f in frames:
        ob.location.y, pinion.rotation_euler.z = travel(f, i, side, gaps[i])
        ob.keyframe_insert("location", index=1, frame=f)
        pinion.keyframe_insert("rotation_euler", index=2, frame=f)


def readout(parent, i):
    """A quarter-turn name drum, with a blank second facet for editorial type."""
    y, z = PLATE
    carriage = part(BRANDS[i]+" • Readout", (0, y, z-.260), parent=parent)
    plate("Bakelite drum", deep, TOP, (1.759, .50, .50), .033, .027, parent=carriage)
    words = ("KFC", "McDonald's", "BOTH")[i]
    text(words, ivory_text, sans, (0, 0, .255), (.72, 1.47, .945)[i],
         (.242, .208, .24)[i], carriage, TOP, .006, .002)
    plate(BRANDS[i]+" • Slate", black, (0, .255, 0), (1.709, .446, .01),
          .034, .004, (-pi/2, 0, 0), carriage)
    for s in (-1, 1):
        x = s*.968
        plate("Trunnion", brass, (x, y, .53), (.185, .544, .696), .075, .04, parent=parent)
        disc("End cap", copper, (x, y, z-.26), .339, .181, .03, AXLE, parent)
        disc("Polished collar", edge, (x-.047*s, y, z-.26), .351, .046, .012, AXLE, parent)
        screw(silver, blued, (x, y, z+.08), .063, s*.72, parent)
        plate("Light trap", bronze, (0, y+s*.284, z+.012), (1.891, .082, .106),
              .028, .022, parent=parent)
        plate("Window trim", edge, (0, y+s*.28, z+.062), (1.865, .044, .036),
              .021, .014, parent=parent)
    for f in frames:
        carriage.rotation_euler.x = drum(f, i)
        carriage.keyframe_insert("rotation_euler", index=0, frame=f)


def instrument(i):
    layer(f"0{i+2} • {BRANDS[i]} • Comparator")
    parent = part(BRANDS[i]+" • Body", (X[i], 0, Z), FRONT)
    disc("Turned shell", bronze, (0, 0, -.316), 1.825, .914, .116, parent=parent, segments=160)
    for d, r, t, mat in [(-.59, 1.846, .14, copper), (-.392, 1.85, .36, wine),
                         (-.194, 1.849, .083, edge), (-.065, 1.866, .185, red)]:
        disc("Lathed drum", mat, (0, 0, d), r, t, .027, parent=parent, segments=160)
    # Deep face and luminous sight glass lie behind the mobile rack assembly.
    disc("Dial ground", deep, (0, 0, .141), 1.504, .02, .006, parent=parent, segments=144)
    plate("Sight glass • channel", black, (0, .05, .161), (1.395, 1.45, .022),
          .104, .006, parent=parent)
    plate(BRANDS[i]+" • Opal", lamp, (0, .04, .177), (1.289, 1.364, .012),
          .032, .005, parent=parent)
    for s in (-1, 1):
        plate("Opal • edge", filament, (s*.616, .04, .185), (.036, 1.305, .006),
              .012, .002, parent=parent)
        for j in range(9):
            t = -.20+.05*j
            plate("Vernier line", bronze, (s*.963, t, .161), (.169 if j%4 == 0 else .084, .018, .01),
                  .007, .003, parent=parent)
        screw(brass, blued, (1.329*s, .01, .164), .077, i*.51+s*.48, parent)
    for s in (-1, 1):
        jaw(parent, i, s)
    ring(parent, "Oiled gasket", shade, 1.43, 1.852, .144, .195, .044)
    ring(parent, "Crown", brass, 1.419, 1.822, .263, .182, .045)
    ring(parent, "Porcelain scale", ivory, 1.48, 1.697, .356, .049)
    ring(parent, "Inner rehaut", copper, 1.413, 1.478, .34, .131)
    ring(parent, "Scarlet hairline", wine, 1.702, 1.758, .348, .076)
    for r, t in ((1.436, .026), (1.479, .012), (1.698, .013), (1.762, .028), (1.813, .02)):
        torus("Fine bead", edge, (0, 0, .382 if r < 1.79 else .317), r, t, parent=parent, segments=160)
    # Faceted tick marks in a single mesh. No uncalibrated numeric scale.
    for major in (False, True):
        pts, polys = [], []
        for j in range(120):
            if (j%5 == 0) != major or min(j, 120-j) <= 4:
                continue
            a = tau*j/120
            length, w = (.147, .035) if major else (.071, .017)
            n = len(pts)
            for dx, dy in ((-w/2, 0), (w/2, 0), (w/2, length), (-w/2, length)):
                pts.append((dx*cos(a)-(1.502+dy)*sin(a), dx*sin(a)+(1.502+dy)*cos(a), .3815))
            polys.append((n, n+1, n+2, n+3))
        mesh("Etched indices", wine if major else deep, pts, polys, parent=parent)
    text(f"0{i+1}", deep, mono, (0, 1.588, .383), .224, .117, parent, TOP, .003, .001)
    for s in (-1, 1):
        screw(copper, bronze, (s*.283, 1.563, .387), .043, s*.67, parent)
    readout(parent, i)
    # A watchmaker's crown on the outside of the shell.
    for r, h, d, mat in ((.19, 1.88, .17, copper), (.278, 1.986, .082, edge),
                         (.255, 2.087, .137, brass), (.274, 2.17, .046, edge)):
        disc("Knurled crown", mat, (0, h, -.26), r, d, .018, FRONT, parent,
             teeth=38 if d == .137 else 0)
    ball("Cabochon", (ruby, yellow, ruby)[i], (0, 2.187, -.26), (.205, .071, .205), parent)
    for s in (-1, 1):
        x = X[i]+.82*s
        disc("Socket", copper, (x, .34, .824), .152, .64, .033)
        for z, r, mat in ((.602, .214, edge), (.711, .17, brass), (.974, .188, edge)):
            disc("Support foot", mat, (x, .34, z), r, .096, .026)


def case():
    layer("01 • Instrument case")
    for z, w, h, d, mat in ((.108, 12.01, .216, 2.12, shade), (.227, 12.11, .096, 2.198, brass),
                            (.411, 11.978, .301, 2.07, wine), (.566, 11.9, .063, 2.05, edge),
                            (.62, 11.782, .065, 1.946, bronze)):
        plate("Swan neck plinth", mat, (0, .364, z), (w, d, h), .422, .028)
    plate("Red cast bridge", red, (0, 1.01, 2.585), (11.465, .723, 2.914), .324, .217)
    for z in (1.25, 3.88):
        plate("Brass web", brass, (0, .936, z), (11.28, .724, .091), .029, .027)
    for x in (-1.94, 1.94):
        disc("Joint • spindle", copper, (x, .199, 2.36), .086, 3.39, .023)
        for z in (1.08, 1.276, 3.949, 4.033):
            disc("Joint • collar", brass, (x, .199, z), .164, .08, .019)
        ball("Finial", edge, (x, .199, 4.088), (.146, .146, .164))
    for s in (-1, 1):
        x = s*5.858
        disc("Side • winding shaft", silver, (x, .355, Z), .191, .502, .02, AXLE)
        disc("Winding handle", brass, (s*6.106, .355, Z), .328, .23, .032, AXLE, teeth=36)
        disc("Red button", red, (s*6.232, .355, Z), .247, .112, .05, AXLE)


def cafe():
    layer("05 • Counter at dusk")
    oak = material("Walnut", "974527", .36, .045, .19, 48, ratio=(.05, 1.3, .8))
    nt = oak.node_tree
    grain = noise(nt, -860, 400, 2.15, 4.1, (.135, 1.32, .449))
    ramp = node(nt, "ValToRGB", -455, 333)
    for elt, x, value in zip(ramp.color_ramp.elements, (.22, .75), ("471e16", "bb683b")):
        elt.position, elt.color = x, rgb(value)
    nt.links.new(grain, ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], principled(oak)["Base Color"])
    plate("Walnut table", oak, (0, -1, -.216), (62, 44, .432), .252, .08)
    for y in (3.7, -2.05, -7.82):
        plate("Joint", shade, (0, y, -.007), (60, .022, .016), .004, .004)
    # Deep café windows and rounded booths. A single physical set across the whole move.
    wall = material("Painted wall", "082732", .523)
    sunset = material("Amber glass", "ffd48e", .48, light=1.12)
    plate("Wall", wall, (0, 14, 5), (76, .422, 21), .18, .078)
    for j in range(-6, 7):
        x = j*5.36
        plate("Glazing", sunset, (x, 13.425, 4.39), (4.57, 7.45, .25), 2.208, .081, FRONT)
        for z in (3.88, 5.713):
            plate("Window rail", teal, (x, 13.219, z), (4.85, .194, .12), .05, .026)
        plate("Mullion", teal, (x, 13.24, 4.39), (.14, .211, 7.6), .06, .028)
        plate("Bench", wine, (x, 7.62, .894), (5.314, 1.02, 3.268), .44, .377)
        plate("Seat roll", red, (x, 7.61, 2.452), (5.314, 1.123, .563), .441, .27)
        for s in (-1, 1):
            xx = x+s*1.68
            disc("Lamp stand", brass, (xx, 8.53, 2.25), .062, 4.47)
            disc("Lamp foot", bronze, (xx, 8.53, 4.489), .233, .119)
            ball("Opaline globe", filament, (xx, 8.53, 4.763), (.302, .302, .34))
    for j in range(-15, 16):
        ball("Bokeh", lamp, (j*1.263, 6.611, 2.73), (.053, .053, .052))


case()
for i in range(3):
    instrument(i)
cafe()
layer("06 • Photography")
area("Window • key", (-4.82, -6.511, 8.27), (0, 0, 2.5), 1332, (5.4, 4.13), (1, .914, .815))
area("Window • rim", (4.71, 2.88, 7.23), (1, .04, 2.31), 1541, (1.69, 6.19), (1, .752, .47))
area("Card • fill", (6.737, -4.98, 4.996), (1, 0, 2.463), 579, (2.11, 5.38),
     (.69, .822, 1), False)
area("Strip • left", (-7.72, .4, 3.76), (-3, 0, 2.4), 419, (.77, 5.2), (1, .63, .34), False)
area("Bounce", (0, -6.92, 1.15), (0, 0, 2.55), 251, (7.72, 1.232), (1, .89, .76), False)
cam = part("Window seat • dolly", data=bpy.data.cameras.new("Macro"))
scene.camera = cam
cam.rotation_mode = "QUATERNION"
cam.data.clip_start, cam.data.clip_end = .06, 95
cam.data.sensor_width, cam.data.sensor_fit = 36, "HORIZONTAL"
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
for f in frames:
    loc, axis, lens, focus, stop, _, _ = camera(f)
    cam.location = loc
    cam.rotation_quaternion = (-Vector(axis)).to_track_quat("-Z", "Y")
    cam.data.lens = lens
    cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = focus, stop
    for key in ("location", "rotation_quaternion"):
        cam.keyframe_insert(key, frame=f)
    for key in ("lens", "dof.focus_distance", "dof.aperture_fstop"):
        cam.data.keyframe_insert(key, frame=f)
for action in bpy.data.actions:
    for channel in action.layers:
        for strip in channel.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene.frame_set(1)
bpy.ops.outliner.orphans_purge(do_recursive=True)
if args.preview:
    render.resolution_percentage = args.scale
    ee.taa_render_samples = args.samples
    for f in args.preview:
        scene.frame_set(f)
        render.filepath = str(out/f"preview_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.file.pack_all()
    for screen in bpy.data.screens:
        for area_ui in screen.areas:
            for space in area_ui.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
                if space.type == "VIEW_3D":
                    space.region_3d.view_perspective = "CAMERA"
                    space.overlay.show_overlays = False
    assert not bpy.data.libraries
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    assert not [ob for ob in scene.objects if ob.type == "FONT"]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"shot.blend"), compress=True, relative_remap=False)
if not args.preview or not (out/"shot.blend").exists():
    (out/"labels.json").write_text(json.dumps(labels(gaps), separators=(",", ":"))+"\n")
