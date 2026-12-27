"""Draw the route receipt with a pen plotter alphabet and two spot inks.

Run with the project's Python and Pillow before opening Blender. No font files
or image resources are read. All units are thousandths of a paper length.
"""
import argparse
from math import cos, pi, sin, sqrt, tau
from pathlib import Path

from PIL import Image, ImageDraw


# Each pair of digits locates a point in a 6 by 9 grid. Slashes lift the pen.
GLYPH = {
    'A': '093069/1767', 'B': '09004061534304/4455684909', 'C': '6140100108194968',
    'D': '09004062674909', 'E': '60000969/0454', 'F': '090060/0454',
    'G': '62401001081959686444', 'H': '0009/6069/0464', 'I': '0060/3039/0969',
    'L': '000969', 'N': '09006960', 'O': '105061685919080110',
    'P': '09005061645505', 'R': '09005061645505/3569', 'S': '615010010314546568591908',
    'T': '0060/3039', 'U': '000819496860', 'W': '0019345960', 'Y': '003460/3439',
    '0': '105061685919080110/0861', '1': '033039/0969', '2': '0210506163060969',
    '3': '005061635424/5465685909'
}


class Press:
    def __init__(self, width):
        self.ratio = width/1000
        self.paper = Image.new('RGB', (width, round(width*(sqrt(2)-1)*2)), '#fff7e6')
        self.pen = ImageDraw.Draw(self.paper)

    def point(self, p):
        return tuple(round(q*self.ratio) for q in p)

    def line(self, path, thick, tint):
        self.pen.line([self.point(xy) for xy in path], tint, max(1, round(thick*self.ratio)),
                      joint='curve')

    def fill(self, path, tint):
        self.pen.polygon([self.point(xy) for xy in path], tint)

    def dot(self, x, y, r, tint, k=1):
        self.pen.ellipse((self.point((x-r*k, y-r)), self.point((x+r*k, y+r))), tint)

    def ring(self, x, y, r, tint, thick, k=1):
        self.pen.ellipse((self.point((x-r*k, y-r)), self.point((x+r*k, y+r))),
                         outline=tint, width=max(1, round(thick*self.ratio)))

    def box(self, x, y, w, h, tint):
        self.pen.rectangle((self.point((x, y)), self.point((x+w, y+h))), fill=tint)

    def letter(self, label, cx, y, h, weight, tint, sx=1., pitch=1.):
        step = h*sx/9.
        x = cx-step*(6*len(label)+(len(label)-1)*pitch*3)/2
        for glyph in label:
            if glyph != ' ':
                for path in GLYPH[glyph].split('/'):
                    points = [(x+int(a)*step, y+int(b)*h/9)
                              for a,b in zip(path[::2], path[1::2])]
                    self.line(points, weight, tint)
                    for a,b in points:
                        self.dot(a,b,weight/2,tint)
            x += (6+3*pitch)*step


def compose(width):
    p = Press(width)
    red, ink, gold, foil, faint = '#d00321', '#272727', '#ffb900', '#bc7a29', '#dfc9a5'
    paper = '#fff7e6'
    # Serial and punch guides lie in the field exposed between the two red tails.
    for x in [412, 963]:
        p.line([(x,43),(x,785)], 1., foil)
        for y in range(59, 785, 20):
            p.ring(x,y,3.9,foil,1)
            p.dot(x,y,2.,faint)
    for a in [40, 788]:
        p.line([(427,a),(948,a)], 2.1, foil)
    for y in [38, 790]:
        for x in [412, 963]:
            p.ring(x,y,7,red,2)
            p.line([(x-13,y),(x+13,y)],1,red)
            p.line([(x,y-13),(x,y+13)],1,red)
    # Winged postal seal. The cutouts and graticule are all plotted strokes.
    cx, cy = 687, 135
    for s in (-1,1):
        for n in range(4):
            x0, x1 = cx+s*67, cx+s*(242-28*n)
            y = 98+21*n
            p.fill([(x0,y), (x1,y), (x1-s*22,y+14), (x0,y+14)], red if n==0 else gold)
        for j in range(12):
            x = cx + s*(117+j*10)
            p.box(x,83,4,4,foil)
    p.dot(cx,cy,83,paper)
    for r, t, c in [(82,2,foil),(75,5,ink),(62,3,ink)]:
        p.ring(cx,cy,r,c,t)
    for j in range(48):
        a = j*tau/48
        p.line([(cx+r*cos(a),cy+r*sin(a)) for r in [65, 71 if j%3==0 else 67]],1.7,ink)
    for k in [.23,.49,.8]:
        p.ring(cx,cy,61,foil,1.6,k)
    for i in range(-3,4):
        y = 16*i
        dx = sqrt(61**2-y**2)
        p.line([(cx-dx,cy+y),(cx+dx,cy+y)],1.7,foil)
    # Original miniature paper-plane pictogram, tilted toward the next shot.
    def badge(coords):
        return [(cx+x,cy+y) for x,y in coords]
    p.fill(badge([(-64,-12),(63,-38),(-32,54),(-25,12)]), paper)
    p.fill(badge([(-60,-11),(58,-36),(-24,8)]), gold)
    p.fill(badge([(-29,47),(58,-36),(-21,14)]), red)
    p.fill(badge([(-23,10),(57,-35),(-6,15),(-29,47)]), red)
    p.letter('ONE WAY FEAST', cx, 245, 44, 8.8, ink, .83, 1.18)
    for n in [316, 656]:
        p.line([(439,n),(934,n)], 3, ink)
        p.line([(439,n+6),(934,n+6)], 1.3, foil)
    # Three lines, three shape grammars. The small paired digits number lanes.
    for row in range(3):
        h = 382+100*row
        p.letter('0'+str(row+1), 471, h-17, 34, 5.8, ink, .89)
        p.line([(510,h-23),(510,h+23)],1.7,foil)
        if row < 2:
            for x in range(443,932,10):
                p.box(x,h+49,4,1.1,faint)
        def point(t):
            return 546+t*359, h+18*sin(2*pi*t+row*.45)*sin(pi*t)
        for seg in range(6):
            tint = gold if row==0 or (row==2 and seg%2==0) else red
            path = [point((seg+i/24)/6) for i in range(25)]
            if tint == gold:
                p.line(path, 5., tint)
            else:
                for k in range(0,24,6):
                    p.line(path[k:k+4], 5., tint)
        for j in range(7):
            x, y = point(j/6)
            c = gold if row==0 or (row==2 and j%2) else red
            r = 14 if j in (0,6) else 10.
            if c==gold:
                p.dot(x,y,r+2,paper)
                p.dot(x,y,r,c)
            else:
                p.box(x-r-2,y-r-2,2*r+4,2*r+4,paper)
                p.box(x-r,y-r,2*r,2*r,c)
            if j in (0,6):
                p.dot(x,y,5.7,paper)
    for j in range(19):
        x = 449+j*26.4
        p.fill([(x,692),(x+10,678),(x+22,678),(x+12,692)], red if j%2 else gold)
    p.letter('BOARDING', 533,710,13,2.6, ink,1.,2.25)
    p.letter('PASS',533,735,19,3.7,ink,1.,2.25)
    p.line([(624,706),(624,761)],1.5,foil)
    # Printer registration bars derive from the title bytes, not a store ID.
    bits = ''.join(f'{ord(c):08b}' for c in 'ONE WAY FEAST')
    for i,bit in enumerate(bits):
        p.box(650+i*2.69,706,1.9 if bit=='1' else .92,44 if i%7 else 52,ink)
    return p.paper


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--width',type=int,default=4096)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    compose(args.width).save(args.out/'letterpress.png')
