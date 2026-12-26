"""Shot choreography in camera space. The path geometry is never rotated separately from the terrain."""
import math

import numpy as np
from scipy.spatial.transform import Rotation

from course import xyz, unit, FPS
from graphics import smooth, blend


def norm_blend(a,b,t):
    return unit((1-t)*a+t*b)


def crossing(route,j,ratio):
    a,b = route.loc[j-1:j+1]
    theta = math.acos(min(1.,a@b))
    look = unit(math.sin((1.-ratio)*theta)*a+math.sin(ratio*theta)*b)
    axis = unit(np.cross(a,b))
    horizontal = np.cross(axis,look)
    return look,horizontal,axis


def pitch(forward,east,north,degrees,roll):
    a,b = math.radians(degrees),math.radians(roll)
    e = east*math.cos(b)+north*math.sin(b)
    n = north*math.cos(b)-east*math.sin(b)
    return np.stack([e,n*math.cos(a)+forward*math.sin(a),forward*math.cos(a)-n*math.sin(a)])


def shot(route,n,cam):
    t = n/FPS
    sweep,boost,release = 0.,0.,0.
    if route.key=='both' and t<12.75:
        # Rise from Kauai, roll slowly along the meridian and hold the great
        # circle across the frame as the traveller passes the equator.
        k = smooth((t+3.9)/8.4)*(1-smooth((t-7.23)/5.52))
        taper = smooth((t-.11)/4.83)
        lift = smooth((t-6.72)/3.8)
        release = smooth((t-7.13)/2.11)
        position = .049 + .42*taper+.53*lift
        focal,side,top = crossing(route,87,position)
        direction = pitch(focal,side,top,26+29*taper-18*lift,5*math.cos(.43*t))
        radius = 1930+446*taper-1030*lift
        anchor = np.array([2570+53*taper,1165+87*taper-87*lift])
        sweep = 1.39-.33*smooth((t-3.3)/5.7)
        boost = .68*smooth((t-2.1)/3.1)*(1-smooth((t-6.77)/2.4))
    elif route.key=='mcd' and 65.6<t<76.55:
        # Bank over Brazil, pull right out during the South Atlantic crossing,
        # then turn west of Mauritius as the last stations light up.
        k = smooth((t-65.6)/4.1)*(1-smooth((t-72.6)/3.95))
        lift = smooth((t-69.85)/3.2)
        focal,side,top = crossing(route,41255,.015+.77*smooth((t-69.4)/5.9))
        focal = norm_blend(xyz(-46.,-13.5),focal,smooth((t-66.2)/3.85))
        top = unit(np.cross(focal,side))
        side = np.cross(top,focal)
        direction = pitch(focal,side,top,31.5-21*lift,4.5-16*lift)
        radius = 2550-1650*lift
        anchor = np.array([2500+253*lift,1200-134*lift])
        sweep = 1.68-.84*lift
        boost = smooth((t-68.8)/1.65)*(1-smooth((t-72.28)/1.72))
    elif route.key=='kfc' and 57.9<t<69.2:
        # Descend over Honshu, then move laterally across the Tokyo–Kyoto section.
        k = smooth((t-57.9)/4.86)*(1-smooth((t-64.7)/4.5))
        phase = smooth((t-59.9)/3.25)
        exit_ = smooth((t-63.4)/4.6)
        lon = 141.44-1.88*phase-6.35*exit_
        focal = xyz(lon,41.75-5.65*phase-2.47*exit_)
        side = xyz(lon+90.,0.)
        top = unit(np.cross(focal,side))
        direction = pitch(focal,side,top,31+15*phase-19*exit_,10.-24*exit_)
        radius = 3670+3240*phase-3370*exit_
        anchor = np.array([2633.,1100.])
        sweep = 1.74+.20*math.sin(t*.26)
    else:
        return cam
    # Interpolate a full orthonormal rig about its instantaneous axis in SO(3).
    # Zoom logarithmically so that scale does not jump at either end.
    original = cam[:3,:3].astype(float)
    delta = Rotation.from_matrix(direction@original.T).as_rotvec()
    orientation = Rotation.from_rotvec(delta*k).as_matrix()@original
    cx,cy,base,cd = cam[4].astype(float)
    r = math.exp(blend(math.log(base),math.log(radius),k))
    x,y,z = orientation@norm_blend(route.cam[n],focal,k*(1-release))
    origin = np.array([cx,cy])
    # At k=0 the ordinary orbital camera and its natural off-axis framing win.
    u,v,q = original@route.cam[n]
    frame = origin+base*math.sqrt(cd*cd-1)/(cd-q)*np.array([u,-v])
    shift = frame*(1-k)+k*anchor-r*math.sqrt(cd*cd-1)/(cd-z)*np.array([x,-y])
    cam[:3,:3] = orientation
    cam[4,:3] = [*shift,r]
    cam[5,0] *= 1+.23*k
    cam[5,2] = blend(cam[5,2],sweep,k)
    cam[5,3] = boost
    return cam
