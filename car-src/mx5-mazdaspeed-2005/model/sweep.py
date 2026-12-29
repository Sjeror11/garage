"""Does a part catch on another one on its way? Used by steps.py; moves() in selftest.py shows what counts.
Parts that sit in their place always touch or overlap a little, so only what the move adds counts:
  new contact   points of both parts are followed along the way. A point that meets the other part from outside, away from where the two
                already cut each other at the start, is caught. Depth = how far aside the part would have to be to miss it, so a wall
                of thin sheet counts as much as a solid block
  deeper        where the two already overlap at the start, only what the overlap grows by
Both in cm. A new contact is measured in the steps of RINGS, so WIDE means that much or more."""
from check import *
SLACK=.25;WIDE=5;RINGS=(SLACK,.5,1,2,3,WIDE);POINTS=1000;NEAR=.3
def points(P):
    """vertices, and points spread evenly over the faces, so that a big flat face isn't only its corners"""
    if not hasattr(P,'pts'):
        T=P.T;a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1);n=min(6000,max(400,len(P.v)));g=np.random.default_rng(1);t=T[np.searchsorted(np.cumsum(a),(np.arange(n)+.5)/n*a.sum()).clip(0,len(T)-1)]
        u,v=g.random((2,n));m=u+v>1;u[m]=1-u[m];v[m]=1-v[m];P.pts=np.concatenate([P.v,t[:,0]+u[:,None]*(t[:,1]-t[:,0])+v[:,None]*(t[:,2]-t[:,0])])
    return P.pts
def pick(p,n):return p if len(p)<=n else p[np.linspace(0,len(p)-1,n).astype(int)]
def enters(Z,p,d,far,back):
    """how far along d the point p first goes into Z from outside, or None. `back`: it may already stand that deep in the surface it is pushed into"""
    s=-back;hit=None
    for _ in range(40):
        h,n,_,t=Z.bvh.ray_cast(p+d*s,d,far-s)
        if h is None:return hit
        s+=t
        if n.dot(d)<0:
            if s>=0:return s
            hit=s                                        # a surface just behind the start: it counts if the point stands in it and has most of the wall still ahead
        elif hit is not None:
            if s>-2*hit:return 0.
            hit=None
        s+=1e-4
    return None
def caught(P,Z,way,cuts,least=0):
    """deepest new contact of the points of P with Z. way: corners of the path, from (0,0,0)"""
    best=least;at=None
    for k,(a,b) in enumerate(zip(way,way[1:])):
        w=b-a;far=float(np.linalg.norm(w))
        if far<.05:continue
        q=points(P)+a;m=((np.minimum(q,q+w)<Z.hi)&(np.maximum(q,q+w)>Z.lo)).all(1);d=V(w/far);u=d.orthogonal().normalized();v=d.cross(u);back=0 if k else SLACK
        for x in pick(q[m],POINTS):
            x=V(x);s=enters(Z,x,d,far,back)
            if s is None:continue
            h=np.array(x+d*s)
            if len(cuts) and (((cuts-h)**2).sum(1).min()<NEAR**2 or P.inside(h)):continue   # P was there from the start, as a stud is that goes through a cover
            if Z.inside(x-d*back):continue
            for r in RINGS:                                                     # every line beside it has to run into the same thing
                if r>best:
                    for i in range(8):
                        t=enters(Z,x+u*(r*math.cos(i*math.pi/4))+v*(r*math.sin(i*math.pi/4)),d,far+r,back)
                        if t is None or abs(t-s)>3*r+.2:break
                    else:best=r;at=h;continue
                    break
            if best>=WIDE:return best,at
    return best,at
there=lambda P,x:P.dist(x,SLACK*1.01)<=SLACK or P.inside(x)
def into(A,B,w,P=None):
    """how deep A, moved by w, stands in B. P: the part that moves, A or B. Where it was at the start doesn't count, such as the hole of a bolt"""
    v=A.v+w;v=pick(v[((v>B.lo)&(v<B.hi)).all(1)],250);d=np.array([B.dist(x) for x in v])
    for i in np.argsort(-d)[:60]:
        if d[i]<.05:break
        if B.inside(v[i]) and not(P and there(P,v[i] if P is A else v[i]-w)):return float(d[i])
    return 0.
def catches(P,Z,way):
    """(depth in cm, place in the car or None) of the worst that P, moved along `way`, does to Z. 0 = it comes past"""
    way=[np.zeros(3),*(np.array(w,float) for w in way)];back=[-w for w in way]
    pairs=np.array(P.bvh.overlap(Z.bvh),int).reshape(-1,2);cuts=pick(crossings(P,Z,pairs),4000) if len(pairs) else []
    best,at=caught(P,Z,way,cuts);b,a=caught(Z,P,back,cuts,best)                 # seen from Z, P comes the other way
    if b>best:best,at=b,a
    if len(cuts):
        start=max(into(P,Z,way[0]),into(Z,P,way[0]))
        for a,b in zip(way,way[1:]):
            for t in np.linspace(0,1,1+max(2,min(8,int(np.linalg.norm(b-a)))))[1:]:
                w=a+(b-a)*t;g=max(into(P,Z,w,P),into(Z,P,-w,P))-start
                if g>max(SLACK,best):best,at=g,None
    return best,at
