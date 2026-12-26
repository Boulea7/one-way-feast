"""Camera controls, Metal bridge and pixel projection for the route films."""
import ctypes as ct
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

from course import ROOT, START, ARRIVAL, FPS, unit, xyz, angles
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'studio/film'))
from graphics import Frame, sk, W, H, smooth, clamp
from lenses import shot


def library():
    with tempfile.TemporaryDirectory(prefix='feast-flight-') as tmp:
        out=Path(tmp)/"render.dylib"
        subprocess.run(["xcrun","clang++","-O3","-std=c++17","-fobjc-arc","-dynamiclib",
                        HERE/"flight.mm","-framework","Metal","-framework","Foundation","-o",out],check=True)
        lib=ct.CDLL(str(out))
    ptr=ct.c_void_p
    number=ct.c_uint
    lib.prepare.argtypes=[ct.c_char_p,number,number,ptr,number,number,ptr,number,ptr,number]
    lib.draw.argtypes=[ptr,number,ptr]
    return lib


def camera(route,index):
    t=index/FPS
    latlon=angles(route.cam[index])
    pull=1-smooth(t/5)
    out=smooth((t-74)/8)
    drift=math.sin(t*.174)*7.0+math.cos(t*.397)*2.8
    shift=23.*pull-34.*out+drift
    lon,lat=latlon[0]+shift,latlon[1]+(-8.*pull+12.*out)+3*math.sin(t*.283)
    forward=xyz(lon,lat)
    right=xyz(lon+90,0)
    top=np.cross(forward,right)
    roll=math.radians(6*math.sin(.21*t+.3)+5*pull-5*out)
    east=right*math.cos(roll)+top*math.sin(roll)
    up=top*math.cos(roll)-right*math.sin(roll)
    radius=930*route.radius[index]+391*pull-196*out+96*math.sin(.37*t)
    x=2620+515*pull-28*math.cos(.171*t)+175*out
    y=1040+285*pull+42*math.sin(.134*t)
    rig=np.array([np.r_[east,0],np.r_[up,0],np.r_[forward,0],[W,H,t,W/H],
                  [x,y,radius,3.60],[1.65,1.,1.78+.58*math.cos(.119*t+.48),0]],dtype=np.float32)
    return shot(route,index,rig)


def project(cam,p):
    x,y,z=cam[:3,:3]@p
    cx,cy,r,cd=cam[4].astype(float)
    k=r*math.sqrt(cd*cd-1)/(cd-z)
    return cx+k*x,cy-k*y,z*cd


class Raster(Frame):
    """Use one shared RGBA buffer for both Metal readback and vector artwork."""
    def __init__(self,art,width):
        self.art=art
        self.w,self.h=width,width*9//16
        self.s=width/W
        self.buffer=np.empty((self.h,self.w,4),np.uint8)
        desc=sk.ImageInfo.Make(self.w,self.h,sk.kRGBA_8888_ColorType,sk.kPremul_AlphaType)
        self.surface=sk.Surface.MakeRasterDirect(desc,self.buffer,self.w*4)
        self.c=self.surface.getCanvas()
        self.c.scale(self.s,self.s)

    def pixels(self):
        self.surface.flushAndSubmit()
        return self.buffer


class Stage:
    def __init__(self,route,art,width):
        self.lib=library()
        self.route=route
        self.screen=Raster(art,width)
        pixels=np.asarray(Image.open(art/'globe'/'atlas.png').convert('RGBA'))
        source=(HERE/'flight.metal').read_bytes()
        mesh=np.ascontiguousarray(route.mesh,dtype=np.float32)
        nodes=mesh[route.indices].copy()
        status=self.lib.prepare(source,self.screen.w,self.screen.h,pixels.ctypes.data,pixels.shape[1],
                                pixels.shape[0],mesh.ctypes.data,len(mesh),nodes.ctypes.data,len(nodes))
        if status:
            raise RuntimeError(f'Metal initialization failed ({status}).')

    def render(self,index):
        cam=camera(self.route,index)
        v=cam.copy()
        v[3,:2]*=self.screen.s
        v[4,:3]*=self.screen.s
        v[5,0]*=self.screen.s
        self.screen.surface.notifyContentWillChange(sk.Surface.kDiscard_ContentChangeMode)
        if self.lib.draw(v.ctypes.data,int(self.route.travel[index]),self.screen.buffer.ctypes.data):
            raise RuntimeError(f"Metal command failed at {index}")
        return self.screen,cam
