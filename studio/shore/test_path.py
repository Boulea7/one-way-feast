"""Small preflight independent of Blender. The screen origin is at upper left."""
from math import dist, degrees, hypot, atan2, cos, sin, radians
import unittest
from path import camera, car, road, FLIGHT, gull, project, move, rear_at, heading, SEA
from island import terrain, shoreline, edge, STACKS

class Shot(unittest.TestCase):
    def test_paper_match(self):
        eye, az, pitch, roll, lens, *_=camera(1)
        self.assertEqual(lens,35.)
        self.assertEqual(az,0.)
        x,y=project(1,(100000.,0.,0.))
        self.assertAlmostEqual(x,.5,places=4)
        self.assertAlmostEqual(y,.43,places=3)

    def test_unbroken_move(self):
        last=None
        rail=[]
        coast=[]
        for f in range(1,289):
            eye, az, pitch, bank, lens, focus, stop=camera(f)
            if last:
                self.assertLess(abs(degrees(az-last[1])),1.68)
                self.assertLess(abs(degrees(pitch-last[2])),.84)
                self.assertTrue(8.<24*dist(eye,last[0])<22.)
            last=eye,az,pitch
            if eye[1]<edge(eye[0],-1): rail.append(f)
            if eye[1]<shoreline(eye[0]): coast.append(f)
            self.assertGreater(eye[2]-terrain(*eye[:2]),1.)
            self.assertGreater(eye[2]-SEA,.99)
            self.assertTrue(23.<=lens<=41.)
            if 111<=f<=257:
                p=gull(f)
                self.assertGreater(p[2]-terrain(*p[:2]),1.2)
                self.assertGreater(p[2]-SEA,1.3)
                self.assertTrue(all(.05<xy<.94 for xy in project(f,p)))
                for rx,ry,w,d,h in STACKS:
                    self.assertGreater(hypot((p[0]-rx)/w,(p[1]-ry)/d),1.85)
        self.assertEqual(rail,list(range(128,289)))
        self.assertEqual(coast,list(range(168,289)))

    def test_road(self):
        prev=None
        for f in range(1,289):
            p,a,k=car(f)
            rear=move(p,a,-1.31,0.)
            if prev: self.assertAlmostEqual(dist(rear,prev),.375,places=4)
            prev=rear
            for x in (-2.25,2.12):
                for y in (-1.1,1.1):
                    q=move(p,a,x,y)
                    # Check against the real road-edge slice at that world x.
                    self.assertGreater(q[1]-edge(q[0],-1),.73)
                    self.assertGreater(edge(q[0],1)-q[1],.73)
            if f<=104:
                x,y=project(f,move(p,a,0.,0.,1.))
                self.assertTrue(.31<x<.74 and .24<y<.89,(f,x,y))

if __name__=='__main__':
    unittest.main()
