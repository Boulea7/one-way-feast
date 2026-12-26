"""Precompute camera paths. Azimuth is the on-screen east vector in map space."""
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import map_coordinates
from plan import distances, interpolate

work = Path(sys.argv[1])
g = dict(np.load(work/'town.npz'))
r = dict(np.load(work/'relief.npz'))
CUT = 565


def at(points, d):
    return np.stack([np.interp(d, distances(points), k) for k in points.T], axis=-1)


def sight(target, width, yaw, pitch, lens, slide, aperture):
    y,p = np.radians([yaw,pitch])
    east = np.array([np.cos(y),np.sin(y),0])
    normal = np.array([np.cos(p)*np.sin(y),-np.cos(p)*np.cos(y),np.sin(p)])
    center = target + east*width*slide
    length = width*lens/36.
    return np.r_[center+length*normal,center,lens,aperture]


def places():
    on = g['drive']
    car = np.vstack((at(g['route'],on[:480]),at(g['bypass'],on[480:])))
    ang = []
    for a,b in [(g['route'],on[:480]),(g['bypass'],on[480:])]:
        delta = at(a,b+1.45)-at(a,b-1.45)
        ang.extend(np.unwrap(np.arctan2(delta[:,1],delta[:,0])))
    return car,np.array(ang)


car, yaw = places()
# Width, azimuth, pitch, lens, subject offset, f-stop, follow fraction, target.
# Opening tracking shot, repeat pass and inspection share a southern viewpoint.
town = [
 (1,10.9,-33,9,43,.067,3.4,1.,0,0,1.10),
 (32,12.9,-28,12,46,.038,3.1,1.,0,0,1.06),
 (58,18,-19,20,46,-.024,2.8,1.,0,0,.93),
 (78,27,-8,33,48,-.065,2.3,.84,-8,-25,.67),
 (97,33,0,38,51,-.088,2.2,.32,-2.3,-24.8,.52),
 (122,34,6,40,54,-.074,2.1,.25,-1.9,-24.9,.62),
 (133,37,7,41,54,-.070,1.9,.33,-1.9,-24.7,.72),
 (149,76,3,51,52,-.072,1.55,.30,0,-13.,.97),
 (168,146,-15,61,50,-.063,1.05,.32,-7,-11.,1.3),
 (187,195,-38,66,47,-.018,.80,.39,-38,30.,1.5),
 (205,179,-44,69,45,-.027,.81,.39,-45,54,1.2),
 (224,148,-44,69,45,-.039,.85,.5,-63,75,1.4),
 (242,105,-40,65,49,-.018,1.05,.57,-88,95,1.3),
 (258,120,-39,64,52,-.03,.96,.66,-74,81,1.2),
 (279,163,-35,62,51,-.04,.93,.58,-38,35.,1.4),
 (298,112,-26,58,50,-.04,1.18,.43,-12,4.,.9),
 (318,56,-12,46,51,-.075,1.79,.48,-9,-19,.78),
 (337,33,0,38,51,-.088,2.2,.32,-2.3,-24.8,.52),
 (362,34,6,40,54,-.074,2.1,.25,-1.9,-24.9,.62),
 (373,37,7,41,54,-.07,1.9,.33,-1.9,-24.7,.72),
 (394,41,9,48,56,-.115,2.1,.15,-1.9,-25,.43),
 (420,35,5,54,60,-.119,2.1,.0,-2.3,-25,.36),
 (458,29,-5,49,64,-.123,2.2,.0,-2.4,-25,.32),
 (480,28,-9,45,66,-.123,2.3,.0,-2.4,-25,.32),
]
fork = [
 (481,32,-150,35,48,-.062,1.95,.82,-118,131,.84),
 (496,37,-141,42,50,-.047,1.78,.64,-122,125,.69),
 (505,51,-136,49,53,-.019,1.74,.52,-126,123,.48),
 (529,136,-128,55,54,-.095,.93,.49,-129,110,1.5),
 (547,369,-121,56,56,-.118,.66,.27,-136,67,1.5),
 (564,1040,-119,57,59,-.143,.51,.22,-172,20,1.5),
]
wide = [
 (565,1120,-119,57,59,-.143,3.2,-235,16),
 (583,3690,-114,56,54,-.137,1.65,-477,-230),
 (602,7100,-107,54,51,-.135,1.42,-809,-808),
 (624,10300,-96,51,49,-.133,1.21,-1620,-1550),
 (652,13980,-84,49,48,-.126,1.05,-2180,-2910),
 (680,15100,-77,50,49,-.115,1.,-2120,-3810),
 (710,15700,-76,52,54,-.112,.91,-2060,-4020),
 (731,15700,-78,53,55,-.11,.94,-2000,-4030),
 (768,16000,-86,54,57,-.107,1.05,-1990,-3980),
]
shots = []
for table in (town,fork,wide):
    for row in interpolate(table,np.arange(table[0][0],table[-1][0]+1)):
        width,rot,pitch,lens,slide,aperture,*other = row
        if len(other)==4:
            frac,x,y,z=other
            loc = frac*car[len(shots)]+(1-frac)*np.array([x,y])
            tgt=np.r_[loc,z]
        else:
            p = np.array(other)
            u,v = (p-r['offset'])/[40,-40]
            z = map_coordinates(r['height'],np.array([[v],[u]]),order=1)[0]
            tgt = np.r_[p,z]
        shots.append(sight(tgt,width,rot,pitch,lens,slide,aperture))
np.savez(work/'frames.npz',cam=shots,car=car,yaw=yaw,cut=CUT)
