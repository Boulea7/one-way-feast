"""Brute-force independent checks of every allowed combination on small samples."""
import math
import random
import unittest

from portfolio import combine


def edges(a):
    return {frozenset((u,v)) for u,v in zip(a[-1:]+a[:-1],a)}


def components(edges):
    groups=[]
    for e in sorted(map(sorted,edges)):
        g=set(e)
        for other in groups[:]:
            if g & other:
                groups.remove(other)
                g.update(other)
        groups.append(g)
    return groups


def brute(a,b,d):
    old,new=edges(a),edges(b)
    groups=components(old^new)
    best=math.inf
    for mask in range(1<<len(groups)):
        pick=set()
        for k,g in enumerate(groups):
            if (mask>>k)&1:
                pick |= g
        candidate=(old&new) | {e for e in old-new if not e<=pick} | {e for e in new-old if e<=pick}
        if len(components(candidate))==1:
            best=min(best,math.fsum(d(*e) for e in candidate))
    return best


class TestExchange(unittest.TestCase):
    def test_enumeration(self):
        rng=random.Random(145)
        count=0
        for n in range(4,41,3):
            for trial in range(34):
                pts=[(rng.random(),rng.random()) for i in range(n)]
                def d(i,j):
                    return math.dist(pts[i],pts[j]) if i and j else 0.
                a=list(range(n))
                b=a.copy()
                for _ in range(trial%9):
                    p,q=sorted(rng.sample(range(1,n),2))
                    b[p:q+1]=b[p:q+1][::-1]
                if trial%11==0:
                    rng.shuffle(b)
                out,stats=combine(a,b,d)
                self.assertEqual(sorted(out),a)
                self.assertEqual(len(out),n)
                self.assertEqual(stats['capped'],0)
                count+=stats['visited']
                self.assertAlmostEqual(brute(a,b,d),math.fsum(d(*e) for e in edges(out)),places=7)
        self.assertGreater(count,0)


if __name__=='__main__':
    unittest.main()
