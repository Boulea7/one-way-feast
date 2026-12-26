"""Bake a miniature of the connecting road network using the Iceland plate."""
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from plan import ZERO, line, T, FOCUS, resample, distances

Image.MAX_IMAGE_PIXELS=175_000_000
root = Path(sys.argv[1])
assets = Path(sys.argv[2])
source = np.load(assets/'dem.npy', mmap_mode='r')
cx,cy = np.rint((ZERO-[291190,454720])/[10,-10]).astype(int)
N = 2880
L, U = cx - 1730, cy - 1070
offset = np.array([291190+10*L+5,454720-10*U-5]) - ZERO
height = np.maximum(source[U:U+N,L:L+N],0)


def mask(layer):
    return np.asarray(Image.open(assets/(layer+'.png')).crop((L,U,L+N,U+N)),dtype='f')/255


def blur(a,sigma):
    return nd.gaussian_filter(a,sigma,mode='nearest')


land = mask('strandlina_flakar')
wet = mask('vatnafar_flakar')*land
roads = mask('samgongur_linur')
h = blur(height*land,2.6)
d = 4
relief = (h[::d,::d]*2.36).astype('f')
rng = np.random.default_rng(1856519687)
# Small, scattered flecks of amber along the cartographic road network.
glow = np.maximum(roads-blur(roads,1.1),0)
density = nd.uniform_filter(roads,27)
noise = rng.normal(size=height.shape).astype('f')
coast = blur(land,1.6)
tide = nd.uniform_filter(land,115)
base = np.zeros((N,N,3),dtype=np.uint8)
rough = blur(height,.84)
dy, dx = np.gradient(rough,5)
shine = np.clip((dx*.71+dy*.6+.48)/np.sqrt(1+dx*dx+dy*dy)-.48,-.86,.94)
snow = np.clip((h + np.clip(rough-blur(height,6.2),-15,20)*3 + 18*noise-95)*.0068,0.,1.)
soil = np.clip(rough-blur(height,12),-13,18)
for c in range(3):
    ocean = (8,30,54)[c]+tide*(13,49,56)[c]+blur(noise,(.4,2.0))*4
    lagoon = (16,77,99)[c]+noise*1.1
    pigment = (36,65,78)[c] + snow*(154,156,149)[c]
    pigment += np.where(shine>0,shine*(148,137,117)[c],shine*pigment*.83)
    pigment += soil*1.53 + noise*2.5
    pigment += (roads*.74+glow*.31)*(61,47,30)[c]
    pigment += density*(26,14,9)[c]
    lit = (pigment*(land-wet)+lagoon*wet+ocean*(1-land))
    lit += (coast*(1-coast))**2*(700,1170,1330)[c]
    base[:,:,c]=np.clip(lit,0,255)
Image.fromarray(base).save(root/'relief.png', compress_level=2)


def sample(p):
    coords = ((np.asarray(p)-offset)/[10*d,-10*d]).T[::-1]
    return nd.map_coordinates(relief,coords,order=1,mode='nearest')


def stamp(p):
    return np.column_stack((p,sample(p)))


def trail(p):
    pts = resample(p,18.)
    z = sample(pts)
    # Actual polyline vertices plus extra samples over successive DEM cells.
    return np.column_stack((pts,nd.maximum_filter1d(z,3)))


with np.load(root/'town.npz') as town:
    route = {k:trail(town[k]) for k in ('original','west','onward','start')}
    route["through"]=route.pop("start")
    route['origin'] = stamp(np.array([town['split'],town['merge']]))
lights = (roads>.48)&(rng.random(roads.shape)<.093)&(land>0)&(wet==0)
ys,xs = np.where(lights)
xy = np.stack((xs,ys),axis=1)*[10,-10] + offset
lamps = stamp(xy)
save = dict(height=relief, offset=offset, stride=d*10, width=N*10,
            lamps=lamps, **route)
print('Relief',offset,relief.shape,'lamps',len(lamps),'water',wet.mean())
np.savez_compressed(root/'relief.npz',**save)
