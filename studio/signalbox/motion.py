"""Choreography in board coordinates. The solver determines all docking positions."""
from math import pi, sin

MAIN, LOOP, REST = -1.45, 1.74, 1.298
PITCH, PERIOD, LAST = 1.30, 192, 768
# (pickup, docking), local frames. The raised lane allows D to pass E.
CUES = (
    {},
    dict(F=(20,56), G=(20,59), H=(20,62), A=(36,72), B=(36,75),
         C=(36,78), E=(36,81), D=(36,84)),
    dict(H=(20,67), F=(26,55), G=(26,58), C=(35,78), D=(35,81),
         E=(35,84), A=(44,75), B=(44,72)),
    dict(B=(20,52), A=(20,55), H=(20,58), F=(32,66), G=(32,69),
         C=(44,78), E=(44,81), D=(44,84)),
)


def ease(f, a, b):
    u = min(1, max(0, (f-a)/(b-a)))
    return u*u*(3-2*u)


def berths(paths):
    slots = {}
    for track, word in enumerate(paths):
        spacing = PITCH if len(word) != 3 else PITCH*1.5
        for i, symbol in enumerate(word):
            x = (i-(len(word)-1)/2)*spacing
            slots[symbol.upper()] = (x, LOOP if track else MAIN, bool(symbol.islower()))
    assert set(slots) == set("ABCDEFGH")
    return slots


def pose(states, key, frame):
    stage = max(0, min(3, int((frame-1)//PERIOD)))
    local = frame-stage*PERIOD
    x1,y1,back = states[stage][key]
    if not stage:
        return x1,y1,REST,0
    x0,y0,front = states[stage-1][key]
    start, end = CUES[stage][key]
    if local <= start:
        return x0,y0,REST,pi*front
    if local >= end:
        return x1,y1,REST,pi*back

    # Parallel transfers use a common horizontal speed to preserve coupling.
    f = local
    dx = dy = 0
    h = .38
    if stage == 1:
        if key in "FGH":
            u,v = ease(f,22,47), ease(f,24,47)
            h = .65
        else:
            u,v = ease(f,43,68), 0
            if key == "D":
                h = 1.81
                dy = 1.13*sin(pi*u)
            elif key == "E":
                h = .71
    elif stage == 2:
        if key == "H":
            u,v = 0,ease(f,25,60)
            h = 2.43
            dx = .83*sin(pi*v)
        elif key in "FG":
            u,v = ease(f,32,51),0
            h = .69 if key == "G" else .38
        elif key in "CDE":
            u,v = ease(f,41,63), ease(f,42,72)
            h = dict(C=.91,D=1.86,E=.69)[key]
            if key == "D":
                dy = .65*sin(pi*v)
        else:
            u,v = ease(f,50,68),0
            if key == "A":
                h = 1.49
                dy = -1.465*sin(pi*u)
    else:
        if key in "BAH":
            u,v = ease(f,25,49),0
        elif key in "FG":
            u,v = ease(f,38,60),ease(f,35,57)
            h = .52
        else:
            u,v = ease(f,51,73),ease(f,58,75)
            h = dict(C=.52,E=.71,D=1.88)[key]
            if key == "D":
                dy = .51*sin(pi*u)
    lift = ease(f,start,start+7)*(1-ease(f,end-8,end))
    spin = ease(f,start+7,end-8)
    angle = pi*(front+(back-front)*spin)
    return x0+(x1-x0)*u+dx, y0+(y1-y0)*v+dy, REST+h*lift, angle


# The headlight visits tile centres on the score's cue frames. Interpolate
# longer unoccupied sections with a cubic whose end speeds match the row.
RADIUS, HALF = .811, 2.731
END = 5.425
LAP = 4*HALF+2*pi*RADIUS


def beat(stage,track):
    return (10,16,26,10)[stage] if not track else (0,15,9,0)[stage]


def hermite(u,length,slope0,slope1):
    return u*u*(3-2*u)*length + u*(1-u)*((1-u)*slope0-u*slope1)


def train(stage,track,paths,f):
    """Local frame -> world XY on centreline, pulse gain."""
    from math import cos
    strength = ease(f,103 if track else 95,105 if track else 97)*(1-ease(f,184,190))
    if not strength or track>=len(paths):
        return 0,0,0
    n = len(paths[track])
    pitch = PITCH*1.5 if n == 3 else PITCH
    extent, dt = pitch*(n-1)/2,beat(stage,track)
    v = pitch/dt
    last = 104+(n-1)*dt
    x = -extent+(f-104)*v
    if not track:
        if f<104:
            x = -END+hermite(max(0,(f-96)/8),END-extent,0,v*8)
        elif f>last:
            u = min(1,(f-last)/(184-last))
            x = extent+hermite(u,END-extent,v*(184-last),0)
        return x,MAIN,strength
    if f<=last:
        return x,LOOP,strength
    u = min(1,(f-last)/(184-last))
    d = extent+hermite(u,LAP-2*extent,v*(184-last),v*(184-last))
    if d<HALF:
        return d,LOOP,strength
    d -= HALF
    if d<pi*RADIUS:
        a = d/RADIUS
        return HALF+RADIUS*sin(a),LOOP-RADIUS*(1-cos(a)),strength
    d -= pi*RADIUS
    if d < 2*HALF:
        return HALF-d,LOOP-2*RADIUS,strength
    d -= 2*HALF
    if d<pi*RADIUS:
        a = d/RADIUS
        return -HALF-RADIUS*sin(a),LOOP-RADIUS*(1+cos(a)),strength
    return -HALF+d-pi*RADIUS,LOOP,strength
