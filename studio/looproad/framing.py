"""Report safe areas occupied by the two route tips, used while staging."""
import sys
import numpy as np
from pathlib import Path
from plan import distances

work=Path(sys.argv[1])
g=dict(np.load(work/'town.npz'))
r=dict(np.load(work/'relief.npz'))
m=dict(np.load(work/'frames.npz'))


def uv(p,c):
    n=c[:3]-c[3:6]
    n/=np.linalg.norm(n)
    u=np.cross((0,0,1),n)
    u/=np.linalg.norm(u)
    v=np.cross(n,u)
    p=p-c[:3]
    return np.array([(p@u),(p@-v)*16/9])/(p@-n)*c[6]/36+.5


for f in (505,517,529,541,547,553,560,564,565,573,583,591,602,612,624,635,644,652,664,680,693,710,721,731,750,768):
    sel=r if f>=m['cut'] else g
    frac=max(.0001,g['alt'][f-481])
    c=m['cam'][f-1]
    paths=[]
    for k in ('original','west'):
        arc=distances(sel[k])
        points=sel[k][arc<frac*arc[-1]]
        points=np.vstack((points,[np.interp(frac*arc[-1],arc,s) for s in sel[k].T]))
        if points.shape[1]==2: points=np.column_stack((points,np.zeros(len(points))))
        paths.append(uv(points,c))
    q=np.hstack(paths)
    print(f,'x %.3f–%.3f   y %.3f–%.3f   centers'%tuple([j for i in q for j in (i.min(),i.max())]),*(p[:,-1].round(2) for p in paths))
