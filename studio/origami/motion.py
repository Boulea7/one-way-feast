"""Baked motion for the four folds, launch and five camera setups."""
from math import atan2, cos, pi, radians, sin

from mathutils import Euler, Vector

from craft import HEEL

CUTS = (1, 49, 97, 169, 241)
END = 288
CONTACT = HEEL + .0002


def ease(f, start, stop):
    t = max(0.,min(1.,(f-start)/(stop-start)))
    return t*t*(3-2*t)


def crease(f, back):
    lag = 0 if back else 1
    corner = ease(f, 12+10*lag, 36+10*lag)
    edge = ease(f, 53+6*lag, 87+6*lag)
    spine = ease(f, 100, 135)
    # The wing comes a little beyond its resting dihedral. The thickness of
    # paper at the root gives it a short, damped return.
    wing = ease(f, 122+3*lag, 153+3*lag)*1.073 - .073*ease(f, 153+3*lag, 165+3*lag)
    return corner, edge, spine, wing


def key(o, f, *attrs):
    for attr in attrs:
        o.keyframe_insert(data_path=attr, frame=f)


def linear(o):
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'


def animate_sheet(paper, shell):
    """Sample the nonlinear bending law, including a pose at every shutter."""
    frames = range(12,169)
    basis = shell.shape_key_add(name='Uncreased', from_mix=False)
    basis.data.foreach_set('co',paper.vertices((0,)*4,(0,)*4).astype('f').ravel())
    for t in frames[1:]:
        shape = shell.shape_key_add(name=f'Bend {t:03d}', from_mix=False)
        shape.data.foreach_set('co', paper.vertices(crease(t,True), crease(t,False)).astype('f').ravel())
        shape.value = 0.
        key(shape,t-1,'value')
        shape.value = 1.
        key(shape,t,'value')
        if t < frames[-1]:
            shape.value = 0.
            key(shape,t+1,'value')
    linear(shell.data.shape_keys)


def hermite(t, keys):
    """Interpolate nonuniformly spaced shots with specified endpoint motion."""
    if t <= keys[0][0]:
        return Vector(keys[0][1:])
    if t >= keys[-1][0]:
        return Vector(keys[-1][1:])
    i = next(i for i in range(len(keys)-1) if t <= keys[i+1][0])
    a,b,c,d = (keys[j] for j in [max(0,i-1),i,i+1,min(len(keys)-1,i+2)])
    dur = c[0]-b[0]
    s = (t-b[0])/dur
    v0,v1,v2,v3 = (Vector(row[1:]) for row in [a,b,c,d])
    x = (v2-v0)*(dur/(c[0]-a[0]))
    y = (v3-v1)*(dur/(d[0]-b[0]))
    return v1+(v2-v1)*(3-2*s)*s*s+x*s*(s-1)**2+y*s*s*(s-1)


GLIDE = (
    (157,0.,0.,CONTACT),
    (162,0.,0.,CONTACT),
    (174,.086,.001,CONTACT),
    (186,.337,.008,.119),
    (199,.828,.055,.193),
    (219,1.85,.185,.212),
    (235,2.86,.14,.354),
    (249,3.85,-.017,.495),
    (262,4.87,-.191,.618),
    (274,5.91,-.23,.807),
    (288,7.23,-.012,1.20),
    (294,7.85,.15,1.405),
)
ATTITUDE = (
    (172,0.,0.),
    (177,0.,0.),
    (186,4.,8.),
    (201,14.,14.),
    (216,16.,9.),
    (232,23.,17.),
    (249,4.,17.),
    (263,-16.,16.),
    (276,-31.,23.),
    (288,-26.,27.),
)


def flight(f):
    speed = hermite(f+.25,GLIDE)-hermite(f-.25,GLIDE)
    pos = hermite(f,GLIDE)
    bank, pitch = hermite(f,ATTITUDE)
    if f < 163:
        pos = Vector((0,0,CONTACT))
    pos.z = max(CONTACT,pos.z)
    # Smooth departure from the runners. Conservatively cap the pitch using
    # the rearmost point of the keel until the paper clears the brass.
    pitch = max(0.,min(pitch,(pos.z-CONTACT)*188))
    yaw = atan2(speed.y,speed.x)*ease(f,165,181)
    return pos, Euler((radians(bank),-radians(pitch),yaw),'XYZ')


def framing(f):
    """Return eye, aim, focus mark, focal length, f-number and lens roll."""
    if f < 49:
        t = ease(f,-5,40)
        eye = Vector((.239-.75*t,-.402-.67*t,.77+1.10*t))
        aim = Vector((.184-.346*t,-.057-.08*t,.013*t))
        return eye, aim, aim, 41.5, 5., 1.-5.*t
    if f < 97:
        t = (f-49)/47.
        eye = Vector((-.824+.858*t,-.151*(1-t)**2,.044+.205*(1-t)**2))
        mark = Vector((-.149+.422*t,.01*cos(pi*t),.023+.045*sin(t*pi)))
        aim = Vector((mark.x,0.,.050+.038*sin(t*pi)-.042*ease(f,75,95)))
        return eye, aim, mark, 29.-3*t, 5.4, -3.+5.*t
    if f < 169:
        eye = hermite(f, [
            (97,-.571,-1.054,1.627),
            (117,-1.14,-.77,1.10),
            (137,-1.30,-.65,.79),
            (150,-1.17,-1.03,.65),
            (168,-.79,-1.46,.75),
        ])
        aim = hermite(f,[(97,-.208,-.129,.006),(119,-.198,.079,.048),
                        (135,-.194,.136,.071),(154,-.186,.058,.034),(168,-.091,.048,.073)])
        return eye, aim, aim, 45.+3.*sin((f-97)*pi/71), 4.2, -4.+8.*ease(f,105,172)
    pos, facing = flight(f)
    if f < 241:
        offset = hermite(f,[
            (169,-.943,-1.27,.486),
            (188,-.49,-1.48,.11),
            (206,.067,-1.51,.337),
            (223,.483,-1.46,.652),
            (240,1.04,-1.235,.35),
        ])
        eye = pos + offset
        aim = pos+Vector((.014,.022,.051-.071*ease(f,188,210)))
        return eye, aim, pos+Vector((0,-.057,.048)), 36.+4.*ease(f,177,229), 2.1, 5.-9.*ease(f,176,217)
    # Final camera is fixed relative to the terminal pass, just under the
    # starboard wing. Its direction and focus decouple as the plane overtakes it.
    last, spin = flight(END)
    crossing = last + spin.to_matrix() @ Vector((-.278,-.151,.009))
    eye = crossing + Vector((.184,-.93,-.869))*(1-ease(f,246,284))
    mark = pos+facing.to_matrix() @ Vector((.048,-.04,.045))
    aim = mark.lerp(eye+Vector((-1.,.059,-.268)),ease(f,259,281))
    focus = mark.lerp(crossing+Vector((-.154,0,.026)),ease(f,275,287))
    return eye, aim, focus, 50.-22.*ease(f,254,285), 3.4+3.5*ease(f,265,283), -3.+10.*ease(f,254,280)


def take(scene, root, shell, paper, cam):
    animate_sheet(paper,shell)
    previous = None
    for f in range(1,END+1):
        root.location, root.rotation_euler = flight(f)
        if f == 1 or f >= 161:
            key(root,f,'location','rotation_euler')
        eye,aim,mark,mm,iris,roll = framing(f)
        cam.location = eye
        q = (aim-eye).to_track_quat('-Z','Y') @ Euler((0.,0.,radians(roll))).to_quaternion()
        if previous is not None and previous.dot(q) < 0:
            q.negate()
        previous = q.copy()
        cam.rotation_quaternion = q
        cam.data.lens = mm
        cam.data.dof.aperture_fstop = iris
        cam.data.dof.focus_distance = max(.072,(mark-eye).dot((aim-eye).normalized()))
        key(cam,f,'location','rotation_quaternion')
        key(cam.data,f,'lens')
        key(cam.data.dof,f,'focus_distance','aperture_fstop')
        # No temporal sample should straddle a cut.
        cut = f in CUTS or f+1 in CUTS or f==END
        scene.render.motion_blur_shutter = 0 if cut else .26 if f < 169 else .325
        key(scene.render,f,'motion_blur_shutter')
    for o in (root,cam,cam.data,scene):
        linear(o)
    for f,label in [(1,'Departure board'),(36,'First corner'),(46,'Second corner'),
                    (49,'Between the leaves'),(87,'Port'),(93,'Starboard'),
                    (97,'V-fold'),(135,'Keel'),(153,'Left wing'),(156,'Right wing'),
                    (169,'Table level'),(178,'Liftoff'),(241,'Oncoming'),(286,'Red wipe')]:
        scene.timeline_markers.new(label,frame=f)
