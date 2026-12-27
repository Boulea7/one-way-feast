"""Samples of a single crane take, with distance computed from the track width."""
from math import cos, radians, sin
import bpy
from chronicle import pose
from lacquer import V, group, obj, key, ramp, spline


# frame, azimuth, elevation, horizontal extent at point of interest, mm,
# horizontal lens shift, f number in model space, focus offset
TRACK = [
    (-19, -7, .8, 5.52,44, .02,.20,0),
    (  1,-15, 1.4,4.52,47, .008,.23,0),
    ( 24,-36, 5.7,3.62,50, .0,.34,0),
    ( 35,-39, 9.1,3.41,51, .0,.38,0),
    ( 56,-28,19.3,3.21,54,-.018,.54,0),
    ( 75,-17,30, 3.64,57,-.058,.67,0),
    ( 94,-12,35, 4.80,60,-.085,.56,-.039),
    (109,-10,36, 5.46,62,-.100,.48,-.19),
    (137, -1,42, 6.35,63,-.114,.56,.49),
    (169,  9,36, 5.89,65,-.125,.49,-.12),
    (181, 11,35, 5.55,65,-.125,.50,-.11),
    (208,  5,30, 3.92,69,-.142,.81,0),
    (232, -6,35, 3.69,69,-.137,.94,0),
    (249,-11,43, 4.16,68,-.143,.84,.06),
    (266,-10,50, 5.41,65,-.130,.62,.02),
    (287, -7,52, 8.63,61,-.092,.44,0),
    (312, -5,33, 9.47,58,-.065,.27,0),
    (338, -4,18,11.92,61,-.022,.15,-.11),
    (359, -2,12,14.34,68,-.009,.134,-.41),
    (385, -1,10.1,15.77,74,-.002,.163,-.59),
    (544, .7,8.6,16.45,78,0,.162,-.69)
]


# Target on the tabletop. Before 93 the point of interest is on the dart.
LOOK = [
    (64,-.56,.04,.64),
    (108,-.454,.199,.65),
    (138,0.,.31,.659),
    (168,.475,.104,.704),
    (178,.421,-.008,.717),
    (207,.0,-1.586,.876),
    (231,.0,-1.575,.894),
    (245,.0,-1.54,.838),
    (263,.0,-1.177,.609),
    (286,.0,-.044,.52),
    (298,.072,.007,.54),
    (314,.56,.132,.711),
    (338,1.67,.489,1.214),
    (363,2.46,.862,2.051),
    (385,2.643,1.04,2.283),
    (544,2.694,1.29,2.391)
]


def staging(f):
    az, el, width, mm, sx, fstop, focus = spline(f,TRACK)
    az, el = radians(az), radians(el)
    distance = width*mm/36
    offset = V((sin(az)*cos(el), -cos(az)*cos(el), sin(el)))
    landing = V(pose(f)[0])+V((.109,-.018,-.018))*(1-ramp(f,58,86))
    point = landing.lerp(V(spline(f,LOOK)),ramp(f,64,96))
    return point+distance*offset, point, mm, sx, fstop, distance+focus


def animate_camera(scene):
    group('19 • Undercrank | one take')
    cam = obj('Dolly',bpy.data.cameras.new('Supper • 47–78 mm'))
    scene.camera = cam
    cam.rotation_mode='QUATERNION'
    lens = cam.data
    lens.sensor_width = 36
    lens.clip_start, lens.clip_end = .087,145
    lens.dof.use_dof = True
    lens.dof.aperture_blades = 9
    lens.dof.aperture_ratio = 1.05
    for f in range(scene.frame_start,scene.frame_end+1):
        eye, look, mm, sx, fstop, distance = staging(f)
        cam.location = eye
        cam.rotation_quaternion = (look-eye).to_track_quat('-Z','Y')
        # Ease out to clear the upper edge and keep the left curtain
        # free for the title as the tray comes into view.
        wide = ramp(f,338,385)
        lens.lens, lens.shift_x = mm*(1-.039*wide), sx-.006*wide
        # Keep the gilt printing apart in depth all the way to the long shot.
        lens.clip_start = distance*.09
        lens.dof.aperture_fstop = fstop
        lens.dof.focus_distance = distance
        key(cam, f, 'location','rotation_quaternion')
        key(lens, f, 'lens','shift_x','clip_start','dof.aperture_fstop','dof.focus_distance')
    for o in (cam,lens):
        for layer in o.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for p in curve.keyframe_points:
                            p.interpolation='LINEAR'
    return cam
