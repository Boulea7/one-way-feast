"""Draw the nine changed links and the resulting path components as SVG."""
import argparse
import math
from pathlib import Path
from xml.sax.saxutils import escape

from two_regions import check, ROOT


def plate(data):
    page = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1500" width="1600" height="1500" role="img" aria-labelledby="title desc">
<title id="title">两组换边，缺一不可</title>
<desc id="desc">单独改变美国两地的连接，会分别留下 211 站或 714 站的孤立环。两处同时调整后，全部肯德基站点仍然连通，距离减少 17.06 公里。</desc>
<defs>
<radialGradient id="sea" cx="80%" cy="3%" r="105%">
<stop stop-color="#132f42"/><stop offset=".5" stop-color="#091927"/><stop offset="1" stop-color="#05101b"/>
</radialGradient>
<pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse">
<path d="M0 36V0H36" fill="none" stroke="#436175" stroke-width="1"/>
</pattern>
</defs>
<rect width="1600" height="1500" fill="url(#sea)"/>
<g font-family="Helvetica Neue, Arial, PingFang SC, Noto Sans CJK SC, Microsoft YaHei, sans-serif">''']
    add = page.append
    white, fog, dim = '#fff8ec', '#b7ccdb', '#86a3b8'
    gold, blue, red, mint = '#ffbf60', '#8ce3f3', '#ff886d', '#92e7bb'

    def label(x, y, text, size, color=white, weight=400, align='start'):
        add(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(text))}</text>')

    def path(d, color, width=2, extra=''):
        add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}/>')

    def dot(x, y, r, color, stroke='none', width=0):
        add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="{width}"/>')

    states = data['states']
    saved = states[0]['edge_sum_km'] - states[-1]['edge_sum_km']
    label(64, 62, 'ONE WAY FEAST     /     KFC      •      24,159 STOPS', 23, blue, 600)
    label(60, 153, '两组换边，缺一不可', 69, white, 700)
    label(1537, 73, '两地同时改线可节省', 27, fog, 500, 'end')
    label(1453, 163, f'{saved:.2f}', 104, gold, 700, 'end')
    label(1537, 161, 'km', 40, gold, 500, 'end')
    label(64, 212, f"两组门店中最接近的两家相隔 {data['min_between_km']:,.2f} 公里。只改其中一组，就会丢下一整圈门店。", 30, fog)

    for j, (name, group) in enumerate(data['changes'].items()):
        x = 64 + j*750
        color = [gold, blue][j]
        add(f'<rect x="{x}" y="261" width="270" height="194" rx="10" fill="url(#grid)" stroke="#2e495c"/>')
        station_ids = {i for pair in group['remove'] for i in pair}
        coords = {p['seq']:(float(p['lon']),float(p['lat'])) for p in data['stations'] if p['seq'] in station_ids}
        lon, lat = zip(*coords.values())
        cx, cy = (max(lon)+min(lon))/2, (max(lat)+min(lat))/2
        factor = math.cos(math.radians(cy))
        scale = min(217/((max(lon)-min(lon))*factor), 151/(max(lat)-min(lat)))
        pts = {i:(round(x+135+scale*factor*(a-cx), 2),round(358-scale*(b-cy), 2)) for i,(a,b) in coords.items()}
        for key in ['remove','add']:
            for u,v in group[key]:
                a,b = pts[u]
                c,d = pts[v]
                if key == 'remove':
                    path(f'M{a} {b}L{c} {d}', fog, 3, 'stroke-dasharray="6 8"')
                else:
                    path(f'M{a} {b}L{c} {d}', color, 5)
        for a,b in pts.values():
            dot(a,b,6,'#061422',white,3)
        dx = x + 300
        label(dx, 291, ['01    /    OK','02    /    WI   +   MI'][j], 23, color, 600)
        label(dx, 342, ['俄克拉何马州','威斯康星州与密歇根州'][j], 33, white, 600)
        label(dx, 393, f"替换 {len(group['add'])} 条连接", 27, fog)
        label(dx, 438, f"{group['old_km']:.2f}  →  {group['new_km']:.2f} km", 29, color, 600)
    path('M65 507H129', fog, 3, 'stroke-dasharray="6 8"')
    label(145, 516, '原连接', 24, fog)
    path('M279 507H343', gold, 5)
    label(359, 516, '新连接', 24, fog)
    label(1536, 516, '局部经纬度投影，北向上。仅画改动的连接，两图比例不同。', 24, dim, 400, 'end')
    path('M64 560H1536','#315066',2)
    label(64, 626, '一条路，还是多出一个环？', 39, white, 600)
    label(1536, 623, '色块内为站数，箭头向左表示这一段倒序通过。', 25, fog, 400, 'end')

    palette = dict(zip('ABCDEFGH', [fog,fog,gold,gold,gold,red,red,blue]))
    def block(x,y,ch):
        key = ch.upper()
        a,b = data['blocks'][key]
        number = b-a+1
        color = palette[key]
        add(f'<rect x="{x-52}" y="{y-30}" width="104" height="60" rx="9" fill="{color}"/>')
        label(x-39,y+10,key,29,'#091621',700)
        label(x+38,y+10,number,27,'#091621',500,'end')
        if ch.islower():
            path(f'M{x+22} {y-46}h-44l9 -8m-9 8l9 8',color,4)

    for j,state in enumerate(states):
        y = 722 + j*161
        terminal = mint if j==3 else white
        label(64,y-5,['补站原序','只改 01','只改 02','两处都改'][j],32,[white,gold,blue,mint][j],600)
        label(64,y+37, f"{state['open_stops']:,} 站相连",26,fog)
        x0,step = 462,119 if state['detached_cycles'] else 137
        word = state['paths'][0]
        a,b = x0-99,x0+step*(len(word)-1)+99
        path(f'M{a} {y}H{b}',terminal,4)
        dot(a,y,8,'#071927',terminal,4)
        path(f'M{b-12} {y-10}l12 10 -12 10',terminal,4)
        for i,ch in enumerate(word):
            block(x0+i*step,y,ch)
        if state['detached_cycles']:
            loop = state['paths'][1]
            right = 1421
            left = right-(len(loop)-1)*step
            path(f'M{left} {y}H{right}q86 0 86 34t-86 34H{left}q-86 0 -86 -34t86 -34',red,4)
            mid = (left+right)/2
            add(f'<rect x="{mid-109}" y="{y+47}" width="218" height="40" rx="20" fill="#42282c"/>')
            label(mid,y+77,f"{state['detached_cycles'][0]} 站独立成环",24,red,600,'middle')
            for i,ch in enumerate(loop):
                block(left+i*step,y,ch)

    path('M64 1280H1536','#315066',2)
    label(64,1336,'A–H 对应补站原序中的连续区间。第 1–1,377 站和第 2,174–24,159 站保持原序，图中省略。',26,fog)
    for j,(key,(a,b)) in enumerate(data['blocks'].items()):
        x = 64 + 185*j
        label(x,1393,key,26,palette[key],700)
        label(x+32,1393,str(a) if a==b else f'{a}–{b}',22,white)
    label(64,1464,'单程食旅   /   2026.12.26   /   球面距离',21,dim,500)
    label(1536,1464,'© OpenStreetMap contributors   ·   ODbL   ·   github.com/Boulea7/one-way-feast',21,dim,400,'end')
    return '\n'.join(page+['</g>','</svg>',''])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--data', type=Path, default=ROOT/'data')
    print(plate(check(cli.parse_args().data)), end='')
