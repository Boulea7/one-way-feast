"""Animate one continuous open path with a bounded, spherical tracking camera."""
import csv
from pathlib import Path
import json
import math

import numpy as np
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parents[2]
START, ARRIVAL = 4, 76
FPS, SECONDS = 24, 84
SIZE = FPS * SECONDS
R = 6371.0088


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-12)


def xyz(lon,lat):
    a,b = np.radians(lon), np.radians(lat)
    return np.stack([np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)],-1)


def angles(p):
    x,y,z=p.T
    return np.degrees(np.arctan2(x,z)), np.degrees(np.arctan2(y,np.hypot(x,z)))


def read(path):
    with (ROOT/path).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def make_strip(loc,times,brand):
    """Subdivide the actual shorter arc. Lift offshore-sized spans above the limb for legibility."""
    u,v=loc[:-1],loc[1:]
    angle=np.arccos(np.sum(u*v,axis=1).clip(-1,1))
    counts=np.maximum(1,np.ceil(angle/math.radians(.18))).astype(int)
    segment=np.repeat(np.arange(len(counts)),counts)
    offsets=np.arange(1,len(segment)+1)-np.repeat(np.cumsum(counts)-counts,counts)
    t=offsets/counts[segment]
    theta=angle[segment]
    # Every input ID gets a vertex, including the colocated pair.
    points=unit(np.sin((1-t)*theta)[:,None]*u[segment]+np.sin(t*theta)[:,None]*v[segment])
    points[t==1]=v[segment[t==1]]
    lift=1+np.sin(t*math.pi)*np.clip((theta-.015)*.21,0,.098)
    points *= lift[:,None]
    clock=times[segment]+t*(times[segment+1]-times[segment])
    values=np.c_[np.vstack([loc[0],points]),np.r_[times[0],clock]*np.r_[brand[0],brand[segment+1]]]
    indices=np.r_[0,np.cumsum(counts)]
    if not np.allclose(values[indices,:3],loc,atol=1.e-9) or np.any(np.diff(np.abs(values[:,3]))<0):
        raise ValueError("The strip did not preserve the path.")
    return values.astype(np.float32),indices


def vector_at(vertices,times,at):
    return np.stack([np.interp(at,times,v) for v in vertices.T],-1)


class Journey:
    def __init__(self,key):
        self.key=key
        stores={s['id']:s for s in read("data/stores.csv") if key=='both' or s['brand']==key}
        route=read(f'data/routes/{key}.csv')
        self.stats=json.loads((ROOT/'data/summary.json').read_text())['routes'][key]
        if set(s['id'] for s in route)!=stores.keys() or len(route)!=len(stores):
            raise ValueError("Expected a permutation of the selected stops")
        self.stops=[stores[r['id']] for r in route]
        self.brands=np.array([1 if r['brand']=='mcd' else -1 for r in self.stops])
        self.km=np.array([float(r['total_km']) for r in route])
        self.loc=xyz(*[np.array([float(s[k]) for s in self.stops]) for k in ('lon','lat')])
        legs=2*R*np.arcsin(.5*np.linalg.norm(np.diff(self.loc,axis=0),axis=1))
        if np.max(np.abs(self.km[1:]-np.cumsum(legs)))>.00001:
            raise ValueError("Distance drift")
        # Travel time is an editorial scale. Allocate extra time to legible
        # transoceanic crossings while keeping all short inner-city hops.
        cost=np.clip(legs,0,400)*.47 + np.maximum(0,legs-400)*1.6 + .40*np.sqrt(legs)+.72
        cost[:min(100,len(cost))]+=3
        a=np.r_[0,np.cumsum(cost)]/cost.sum()
        self.times=START+(ARRIVAL-START)*a
        # Reserve a distinct musical phrase for each close-up, without
        # reordering, skipping or duplicating a stop. Keys are 1-based.
        anchors = {
            'both': [(87,4.65),(88,7.80)],
            'kfc': [(19850,59.9),(20447,63.95),(20750,65.8),(21314,67.2)],
            'mcd': [(41255,70.0),(41256,74.0)],
        }[key]
        pairs = [(1,START), *anchors, (len(route),ARRIVAL)]
        self.times = np.interp(self.times,[self.times[i-1] for i,_ in pairs],[t for _,t in pairs])
        self.times[-1]=float(ARRIVAL)
        self.mesh,self.indices=make_strip(self.loc,self.times,self.brands)
        self.vertices=self.mesh[:,:3].astype(float)
        self.clock=np.abs(self.mesh[:,3]).astype(float)
        self.sec=np.arange(SIZE)/FPS
        self.pos=vector_at(self.vertices,self.clock,self.sec)
        self.dist=np.interp(self.sec,self.times,self.km)
        self.visits=np.searchsorted(self.times,self.sec,side='right').clip(1,len(route))
        self.travel=np.searchsorted(self.clock,self.sec,side='right').clip(1,len(self.mesh))
        self.cam,self.radius=self.frame()

    def frame(self):
        front=unit(self.pos)
        def blur(v,width):
            return gaussian_filter1d(v,width*FPS,axis=0,mode='nearest',truncate=3.8)
        smooth=unit(blur(front,1.9))
        turn=np.arccos(np.sum(front*smooth,axis=1).clip(-1,1))
        if turn.max()>.9:
            smooth=unit(blur(front,1.55))
        delta=1-np.sum(front*smooth,axis=1)
        radius=1.0+.23*np.exp(-12*blur(delta,1.4))
        return smooth, radius


if __name__=='__main__':
    for k in ['kfc','mcd','both']:
        r=Journey(k)
        speed=np.degrees(np.linalg.norm(np.diff(r.cam,axis=0),axis=1))*FPS
        angular=np.degrees(np.arccos(np.sum(unit(r.pos)*r.cam,axis=1).clip(-1,1)))
        print(k,'peak',speed.max(),'degrees/sec. offset',angular.max(), 'avg/max km',r.km[-1]/(ARRIVAL-START),np.diff(r.dist).max()*FPS)
        for sec in range(4,77,2):
            i=sec*FPS
            lon,lat=angles(r.pos[i])
            row=r.stops[r.visits[i]-1]
            print(f'{sec:02d} {r.visits[i]:5d} {row["country"]} {lat:5.1f} {lon:6.1f} {row["city"][:16]}')
