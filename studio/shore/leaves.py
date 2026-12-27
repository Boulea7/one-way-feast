"""Cut, creased and hand-tinted foliage. Frond tips flex in the wind."""
from math import sin, cos, pi, tau, exp, sqrt
from mathutils import Vector as V
from path import road, move, blend, SEA, clamp
from island import edge, terrain, shoreline
from workshop import Batch, U, pick, mat, palette, slab, ribbon, key, ellipsoid


def foliage():
    bole=palette('Palm fibre','754226 a56a37 734b2f 5a3928 8a512b',
                 grain=22,dis=.013,stretch=(.34,.34,1.8))
    ivory=mat('Frond ribs','a3a73d',.49,.0,.02)
    pinna=palette('Cut green leaves','1b6342 0d6744 2c7d38 598b2a 317438 97a426 407c2e',
                  rough=.49,emit=.042)
    husk=palette('Green coconuts','9b7934 74793c c78d35',rough=.46)
    shade=palette('Understorey','245f39 204937 477e31 4b732e 204e3c 145439 506f27',
                  rough=.61,emit=.036)
    tip=palette('New shoots','6d951d 97a82b b1b938 83a72e',rough=.58,emit=.083)
    red=palette('Hibiscus','ec2919 f23b1b f76624 e61b39 ff413a',rough=.41,emit=.16)
    pollen=mat('Hibiscus anthers','ffaf0d',.4,emit=.34)

    def palm(x,y,z,h,a,lean,n,wind=False):
        b=Batch()
        def trunk(t):
            d=h*lean*(t*t*.86+.18*t)
            return V((x+d*cos(a)+h*.035*sin(pi*t),
                      y+d*sin(a)+h*.018*sin(pi*t*2),
                      z+h*t))
        def waist(t):
            return h*(.0206-.0041*t+.023*exp(-16.*t))
        for i in range(25):
            rings=[]
            for j,k in ((0,1.),(.146,1.15),(1.,1.)):
                t=(i+j)/25
                c=trunk(t)
                r=waist(t)*k
                rings.append([c+V((r*cos(q*tau/9),r*sin(q*tau/9),.07*r*cos(q*tau/9)))
                              for q in range(9)])
            b.loft(pick(bole),rings,False)
        for i in range(9):
            t=i*tau/9
            b.tube(pick(bole),trunk(.071),trunk(0)+V((cos(t),sin(t),-.41))*h*.062,h*.012,6)
        c=trunk(1.)
        p=V((0,0,1))
        for i in range(12):
            t=2.39996*i
            o=c+V((cos(t),sin(t),-U(.19,1.16)))*h*.025
            if i%2==0:
                ellipsoid(b,pick(husk),o,(h*.016,h*.016,h*.022),7,5)
            b.tube(pick(bole),trunk(.942),c+V((cos(t),sin(t),.42))*h*.041,h*.009,5)
        # Alternate phyllotaxis. Middle leaflets are substantially longer than the tip.
        leaf_start=len(b.v)
        for i in range(16):
            t=2.39996*i+1.28+a+U(-.18,.18)
            d=V((cos(t),sin(t),0))
            l=V((-sin(t),cos(t),0))
            length=h*U(.355,.534)*(1.-.64*blend((i-11)/5))
            altitude=.3+.87*(i/16)**2+U(-.087,.09)
            drop=.65-.22*(i/16)+U(-.061,.065)
            twist=U(-.15,.17)
            def stem(q):
                return c+length*(q*d+p*(q*altitude-q*q*drop)+l*twist*q*q)
            for j in range(7):
                b.tube(ivory,stem(j/7),stem((j+1)/7),h*.0035*(1.-.117*j),5)
            base=pick(pinna[:5]) if i<8 else pick(pinna[2:])
            alt=pick(pinna)
            for side in (-1,1):
                for j in range(n):
                    s=.043+.935*j/n
                    step=.921/n
                    span=(.049+.165*sin(pi*s)**.77)*U(.83,1.16)*length
                    bend=span*U(.28,.71)
                    diag=span*(.21+.58*s)
                    v=side*l*span
                    mid=stem(s+step*.53)
                    start=stem(s)
                    end=stem(s+step*1.22)
                    root=mid+v*.29+d*diag*.28+p*(.059*span)
                    lobe=mid+v*.81+d*diag*.78-p*(bend*.38)
                    tail=mid+v+d*diag-p*bend
                    wid=d*step*.44*length
                    slab(b,base,[start,root-wid,lobe-wid*.62,tail,lobe,root])
                    slab(b,alt if j%5==0 else base,[end,root+wid,lobe+wid*.62,tail,lobe,root])
        tree=b.finish('Trade-wind palm',loc=(0.,0.,0.))
        if wind:
            tree.shape_key_add(name='Still')
            k=tree.shape_key_add(name='Trade wind')
            v=V((-.061,.23,-.085))
            for i in range(leaf_start,len(b.v)):
                start=V(b.v[i])
                inertia=min(1.45,((start-c).length/(h*.38))**1.87)
                k.data[i].co=start+v*inertia
            for f in range(1,290,4):
                k.value=.48+.33*sin(f*.078+.61*x)+.17*cos(f*.177+.1*x)
                key(k,f,'value')

    # The two seaward palms pass over the windows, casting moving slats of sunlight.
    for s,side,extra,h,a,lean in [
            (-5.,1,1.2,9.6,-1.06,.28),(1.,-1,1.72,9.,1.65,.17),
            (5.,1,1.15,7.4,-1.55,.25),(9.,1,1.62,10.1,-.98,.19),
            (12.,-1,1.28,8.2,1.84,.35),(17.,1,1.18,8.73,-1.27,.26),
            (22.,-1,1.01,9.2,1.59,.174),(26.,-1,1.56,8.22,.54,.22),
            (32.,1,1.61,8.54,-1.32,.18),(38.,1,1.18,9.85,-1.95,.31),
            (43.,-1,1.68,7.2,2.11,.18),(53.,1,1.45,10.3,-1.35,.31),
            (58.,-1,1.42,9.6,-1.06,.22),(61.,-1,1.68,7.3,-1.85,.31)]:
        x,y,_=road(s,side*(4.+extra))
        palm(x,y,terrain(x,y)-.08,h,a,lean,17,side<0 and s>9 and s<47)
    for s in (69.,73.,79.,83.,99.,108.,131.):
        x,y,_=road(s,-5.73)
        palm(x,y,terrain(x,y)-.15,U(6.,10.),U(-2.3,-.24),U(.11,.38),8)
    for x,lean,h in [(66.,.27,6.6),(71.5,.33,8.2),(78.,.35,8.7),
                      (91.,.18,8.4),(94.,.24,6.83),(102.,.21,9.62),
                      (105.,.27,8.34),(128.,.2,6.7)]:
        y=shoreline(x)+4.7
        palm(x,y,terrain(x,y)-.21,h,U(-2.9,-.41),lean,11)

    b=Batch()
    def bush(x,y,z,r,n,detailed=True):
        q=V((x,y,z))
        phase=U(0.,tau)
        for i in range(n):
            a=phase+2.39996*i
            u=i/n
            h=r*(1.19-.72*u)*U(.72,1.15)
            length=r*(.21+u)*U(.62,1.1)
            d=V((cos(a),sin(a),0.))
            v=V((-sin(a),cos(a),0.))
            w=V((0.,0.,1.))
            mid=q+d*length*.43+w*h*.81
            point=q+d*length+w*(h*(1.-.34*u))
            wide=v*min(length*.45,h*.31)
            m=pick(shade) if i>2 else pick(tip)
            if detailed:
                knee=q+d*length*.17+w*h*.47
                hump=q+d*length*.76+w*h*(1.02-.22*u)
                for sign in (-1,1):
                    slab(b,m,[q,knee+wide*sign*.51,mid+wide*sign,
                         hump+wide*sign*.48,point,hump+w*h*.052,mid+w*h*.051,knee+w*h*.03])
            else:
                slab(b,m,[q,mid-wide,point,mid+wide])
    for i in range(645):
        side=pick((-1,1))
        x=U(-16.,80.)
        d=U(.25,2.31)
        y=edge(x,side)+side*d
        r=min(.88*d,U(.13,1.37))
        z=terrain(x,y)-.057
        bush(x,y,z,r,11,d<1.4)
        if d<1.83 and sin(.69*x)>.12 and U(0.,1.)<.61:
            for j in range(4):
                px=x+U(-.45,.45)*r
                py=y+U(-.42,.42)*r
                pz=z+U(.68,1.17)*r
                R=U(.046,.127)
                m=pick(red)
                p=V((px,py,pz))
                for k in range(5):
                    a=k*tau/5+.71*i
                    e=V((cos(a),sin(a),.56))
                    v=V((-sin(a),cos(a),0.))
                    q=p+R*e*.68
                    slab(b,m,[p,q+R*v*.49,q+R*(e*.24+v*.38),p+e*R,q+R*(e*.24-v*.38),q-R*v*.49])
                b.tube(pollen,p,p+V((.11*R,-.26*R,.91*R)),R*.112,5)
    b.finish('Red hibiscus and banana leaves')

    b=Batch()
    for i in range(1240):
        side=pick((-1,1))
        x=U(-5.,153.)
        y=(edge(x,1)+U(2.,18.) if side==1 else
           U(shoreline(x)+1.8,edge(x,-1)-1.87))
        z=terrain(x,y)
        if z<SEA+1.21: continue
        r=U(.38,1.66)
        ellipsoid(b,pick(shade),(x,y,z+.13*r),(r,r*.91,r*.84),6,4)
        if U(0.,1.)<.51: bush(x,y,z+.31*r,r*.92,9,False)
    b.finish('Laurel crowns along the valley')
