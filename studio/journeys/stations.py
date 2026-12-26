"""Anchor bilingual signs to actual visits. Keep the marker, mileage and arrival time distinct."""
import json
import unicodedata
from dataclasses import dataclass

import numpy as np

from course import FPS, SIZE, R, read, xyz
from tracking import HERE, camera, project, H, W
from graphics import PAPER, GOLD, RED, INK, width, gate, ease, smooth

PROGRAM = {
    'kfc': ('01', '只吃肯德基', 'KFC', '新西兰', '赤潮', RED),
    'mcd': ('02', '只吃麦当劳', "McDONALD’S", '毛里求斯', '琥珀', GOLD),
    'both': ('03', '两家一起吃', 'KFC  +  McDONALD’S', '毛里求斯', '万家灯火', GOLD)
}


def plain(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()


def itinerary(route):
    """Recheck station and nearest reference points when rebuilding after a data change."""
    records = json.loads((HERE / 'landmarks.json').read_text())[route.key]
    places = {}
    for city in read('data/places.csv'):
        loc = xyz(float(city['lon']), float(city['lat']))
        places.setdefault((city['country'], plain(city['name'])), []).append(loc)
    if records[0][0] != 1 or records[-1][0] != len(route.stops):
        raise ValueError('Wrong endpoints')
    for i, (seq, key, zh, en) in enumerate(records):
        shop = route.stops[seq-1]
        if shop['id'] != key or (i and records[i-1][0] >= seq):
            raise ValueError((key, seq, zh))
        if 0 < i < len(records)-1:
            origins = places[(shop['country'], plain(en))]
            chord = min(np.linalg.norm(route.loc[seq-1] - p) for p in origins)
            if 2*R*np.arcsin(chord/2) > 11:
                raise ValueError((key, zh, chord*R))
    return records


@dataclass
class Label:
    seq: int
    name: str
    en: str
    brand: str
    arrival: float
    begin: float
    end: float
    xy: np.ndarray
    direction: int
    above: int
    offset_x: int
    offset_y: int
    span: int

    def draw(self, f, n):
        t = n/FPS
        a = gate(t, self.begin, self.end, .35, .34)
        if not a:
            return
        x, y, depth = self.xy[n]
        if depth <= 1.012:
            raise ValueError((self.name, n, 'behind limb', depth))
        rise = ease((t-self.begin)/.62)
        falling = smooth((self.end-t)/.37)
        anchor = rise * falling
        side, side_y = self.direction, self.above
        stroke = 0xffCEDFE5
        color = RED if self.brand == 'kfc' else GOLD
        if self.seq == 1:
            info = '起点'
        elif self.end > 83:
            info = '终点'
        else:
            info = '附近'
        # The name belongs to a fixed store on the globe, not to the fast moving head.
        vx, vy = x + self.offset_x*side, y + self.offset_y*side_y
        dx = vx + 31*side
        left, right = (vx, vx+self.span) if side>0 else (vx-self.span, vx)
        cx = (left+right)/2
        title_y = vy-34 if side_y<0 else vy+105
        english_y = vy-132 if side_y<0 else vy+52
        if side_y>0:
            title_y, english_y = vy+95, vy+160
        # A soft elliptical burn beneath the type, without a caption panel.
        f.c.save()
        f.c.translate(cx,vy+96*side_y)
        f.c.scale(1., 221/(self.span*.5+175))
        f.haze(0,0,self.span*.5+175,0xff00050f,.81*a)
        f.c.restore()
        f.line(x,y,vx,vy,INK,.8*a,9,8)
        f.line(x,y,x+(vx-x)*min(1.,anchor*2),y+(vy-y)*min(1.,anchor*2),stroke,a*.88,3)
        f.line(vx,vy,vx+side*self.span*max(0.,anchor*2-1),vy,stroke,a*.76,2.6)
        f.dot(x,y,14,INK,a*.9)
        f.dot(x,y,10,color,a)
        f.dot(x,y,6,PAPER,a)
        f.dot(x,y,17+9*(1-rise),PAPER,a*.87,2.7)
        al = 'l' if side>0 else 'r'
        b = a*smooth((t-self.begin-.087)/.36)
        offset = (1-rise)*48
        dx -= offset*side
        brand = 'KFC' if self.brand=='kfc' else 'MCD'
        lower = f'{self.en}   /   {brand}'
        f.text(lower, dx, english_y, 37, 'mono', 0xffD4F5FC, b, al, 1.25, 11)
        word = self.name
        whole = width(word, 83, 'bold', 3) + 24 + width(info, 44, 'medium', 2)
        base = dx if side>0 else dx-whole
        f.text(word, base, title_y, 83, 'bold', PAPER, b, 'l', 3, 15)
        f.text(info, base+whole, title_y-4, 44, 'medium', PAPER, b, 'r', 2, 12)
        f.line(vx,vy,vx+side*58*rise,vy,color,b,6)


def place(points, head, span):
    """Choose a quadrant once per shot. Never reverse a leader while visible."""
    variants = [(sx,sy,ox,oy) for sx in (1,-1) for sy in (-1,1)
                for ox in (-128,0,92,172,254,318,398,485,562)
                for oy in (64,137,189,248,328,407,497,576,660)]
    sx,sy,ox,oy = np.array(variants)[:,:,None].transpose(1,0,2)
    x0 = points[:,0]+ox*sx-np.where(sx<0,span,0)
    x1 = x0 + span
    y0 = points[:,1]+oy*sy-np.where(sy<0,189,0)
    y1 = y0 + 189
    margin = np.minimum.reduce([x0-1350,W-x1-116,y0-114,H-y1-166]).min(axis=1)
    dx = np.maximum(0, np.maximum(x0-head[:,0], head[:,0]-x1))
    dy = np.maximum(0, np.maximum(y0-head[:,1], head[:,1]-y1))
    d = np.hypot(dx,dy)
    cost = 10000*np.maximum(0,-margin) + np.maximum(0,136-margin)*.3
    cost += np.maximum(120-d,0).mean(axis=1)*3 + np.maximum(0,106-d.min(axis=1))*12
    cost += ((1+sy)*7+(1-sx)*3 + .18*np.abs(172-ox) + .21*np.abs(248-oy)).ravel()
    i = np.argmin(cost)
    return (*variants[i], margin[i], d[i].min())


class Plan:
    def __init__(self, route, verbose=False):
        self.route = route
        self.angles = np.stack([camera(route, i) for i in range(SIZE)])
        self.pins = np.stack([project(c,p) for c,p in zip(self.angles,route.pos)])
        self.records = itinerary(route)
        self.labels = []
        self.visible = [None]*SIZE
        center = [route.times[s-1] for s, _, _, _ in self.records]
        center[0] = 2.6
        center[-1] = 78.2
        for i, (seq, key, name, en) in enumerate(self.records):
            arrival = route.times[seq-1]
            prev = center[i-1] if i else -5
            nxt = center[i+1] if i+1<len(center) else 92
            b = max((center[i]+prev)/2+.10, center[i]-1.46) if i else .18
            e = min((center[i]+nxt)/2-.10, center[i]+1.73) if i+1<len(center) else 85.
            if not i:
                e = 4.46
            if i == len(center)-1:
                b = 75.13
            if route.key=='mcd' and i==len(center)-2:
                e = min(e,69.58)
            pos = route.loc[seq-1]
            xyzs = np.stack([project(c, pos) for c in self.angles])
            ix = np.where((route.sec>b) & (route.sec<e))[0]
            span = round(max(width(name,83,'bold',3)+125, width(en+'   /   KFC',37,'mono',1.25)))+65
            # Lengthen the time in view when possible, shorten a shot only when the Earth hides it.
            while True:
                pts = xyzs[ix]
                sx, sy, ox, oy, margin, clear = place(pts, self.pins[ix], span)
                if margin >= 0 and np.min(pts[:,2])>1.012 and clear>92:
                    break
                if len(ix) <= 46:
                    if margin<0 or np.min(pts[:,2])<=1.012 or clear<50:
                        raise ValueError(('Unsafe landmark',name,margin,pts[:,2].min(),clear))
                    break
                if abs(route.sec[ix[0]]-center[i]) > abs(route.sec[ix[-1]]-center[i]):
                    ix = ix[1:]
                    b = (ix[0]-1)/FPS
                else:
                    ix = ix[:-1]
                    e = (ix[-1]+1)/FPS
            if verbose:
                print(f'{seq:5} {name:8} {b:5.2f} {arrival:5.2f} {e:5.2f}  '
                      f'{sx:2} {sy:2}  edge {margin:4.0f}   clear {clear:4.0f}   z {pts[:,2].min():.2f}')
            item = Label(seq,name,en,route.stops[seq-1]['brand'],arrival,b,e,xyzs,sx,sy,ox,oy,span)
            self.labels.append(item)
            for j in ix:
                if self.visible[j]:
                    raise ValueError('Overlapping chapter markers')
                self.visible[j] = item
        self.validate(verbose)

    def validate(self, verbose):
        r = self.route
        if not (r.visits[0] == 1 and r.visits[-1] == len(r.stops)
                and np.all(np.diff(r.visits)>=0) and np.all(np.diff(r.dist)>=0)
                and np.all(np.diff(r.times)>0) and r.travel[-1]==len(r.vertices)
                and np.array_equal(np.sign(r.mesh[r.indices,3]),r.brands)
                and np.max(np.abs(r.clock[r.indices]-r.times))<.000005):
            raise ValueError("Bad motion clock or missed stops")
        x,y,z = self.pins.T
        speed = np.degrees(2*np.arcsin(.5*np.linalg.norm(np.diff(self.angles[:,2,:3],axis=0),axis=1)))*FPS
        if verbose:
            print(f'{r.key}  X {x.min():.0f}..{x.max():.0f}  Y {y.min():.0f}..{y.max():.0f}  '
                  f'Z >= {z.min():.2f}  max {speed.max():.1f}°/s, mean {speed.mean():.1f}°/s')
        if x.min()<1380 or x.max()>W-88 or y.min()<95 or y.max()>H-140 or z.min()<=1.02:
            raise ValueError('The tracking light fell outside the projection')


if __name__ == "__main__":
    from course import Journey
    for key in PROGRAM:
        Plan(Journey(key), verbose=True)
