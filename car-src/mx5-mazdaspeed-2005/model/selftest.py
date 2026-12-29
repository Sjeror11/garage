"""Breaks good parts on purpose and expects attach.py or joints.py to notice, and moves simple shapes past each other for sweep.py:  python3 model/selftest.py   (45 s)
Run it after a change to one of them.  --moves  only the shapes (2 s)"""
import os,sys,subprocess,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from check import *
import bmesh
def shape(n,*boxes,rods=()):
    """boxes (middle, size) and upright rods (middle, radius, height)"""
    bm=bmesh.new()
    for c,s in boxes:
        for v in bmesh.ops.create_cube(bm,size=1)['verts']:v.co=V([v.co[i]*s[i]+c[i] for i in range(3)])
    for c,r,h in rods:
        for v in bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r,radius2=r,depth=h)['verts']:v.co+=V(c)
    me=bpy.data.meshes.new(n);bm.to_mesh(me);bm.free();return Part(bpy.data.objects.new(n,me))
def moves():
    """what sweep.py has to notice, and what it has to leave alone"""
    import sweep
    cover=shape('cover',((0,0,.1),(20,20,.2)));floor=shape('floor',((0,0,-1),(30,30,2.1)));sheet=shape('sheet',((0,0,-.05),(30,30,.12)));wall=shape('wall',((0,0,10),(40,40,.1)))
    side=shape('side',((10.3,0,5),(.1,30,8)));edge=shape('edge',((10.05,0,6),(.3,30,.1)));bolt=shape('bolt',rods=[((0,0,-1),.4,3),((0,0,.6),.7,.4)]);stud=shape('stud',rods=[((5,5,2),.4,6)])
    holed=shape('holed',((-2.75,0,.1),(14.5,20,.2)),((7.75,0,.1),(4.5,20,.2)),((5,-2.75,.1),(1,14.5,.2)),((5,7.75,.1),(1,4.5,.2)));bad=0
    for what,p,q,way,want in [('cover lifts off the floor it sits in',cover,floor,[(0,0,15)],0),('cover is pushed into the floor',cover,floor,[(0,0,-3)],1),
      ('cover lifts off a thin sheet',cover,sheet,[(0,0,5)],0),('cover slides along the sheet',cover,sheet,[(8,0,0)],0),('cover is pushed through the sheet',cover,sheet,[(0,0,-5)],1),
      ('cover goes through a thin wall',cover,wall,[(0,0,15)],1),('cover stops before the wall',cover,wall,[(0,0,8)],0),('cover comes past a side wall',cover,side,[(0,0,15)],0),
      ('cover turns off into the side wall',cover,side,[(0,0,4),(5,0,4)],1),('cover brushes an edge by a millimeter',cover,edge,[(0,0,15)],0),
      ('bolt comes out of a block without a hole',bolt,floor,[(0,0,5)],0),('bolt comes out, then hits the wall',bolt,wall,[(0,0,4),(0,0,14)],1),
      ('cover without a hole lifts off a stud',cover,stud,[(0,0,10)],0),('cover with a hole lifts off the stud',holed,stud,[(0,0,10)],0),('cover with a hole slides into the stud',holed,stud,[(4,0,0)],1)]:
        d=sweep.catches(p,q,way)[0];ok=(d>0)==bool(want);bad+=not ok;print('ok    ' if ok else 'WRONG ',what,'|',f'{d:.2f}' if d else 'free')
    return bad
bad=moves()
if '--moves' in sys.argv:sys.stdout.flush();os._exit(bool(bad))
obs={o.name:o for o in load()};D=WORK+'/selftest';os.makedirs(D,exist_ok=True)
def move(o,d,sel=None):
    for v in o.data.vertices:
        if sel is None or sel(o.matrix_world@v.co):v.co+=V(d)
CASES=[('moved_away','turbocharger',lambda o:move(o,(12,0,6)),'FLOATS'),
 ('poked_in','alternator',lambda o:move(o,(-2,0,0)),'APART'),
 ('cut_in_two','oil_pan',lambda o:cut(o),'IN PIECES'),
 ('beside_hole','iat_sensor_1',lambda o:move(o,(0,.6,0)),'NO SEAT'),
 ('one_bolt_off','gearbox_bolts',lambda o:far(o),'FLOATS')]
def cut(o):
    bm=bmesh.new();bm.from_mesh(o.data);y=sum(v.co.y for v in bm.verts)/len(bm.verts);bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs(f.calc_center_median().y-y)<2.5 or min(v.co.y for v in f.verts)<y<max(v.co.y for v in f.verts)],context='FACES');bm.to_mesh(o.data);bm.free()
def far(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();seen={bm.verts[0]};st=[bm.verts[0]]
    while st:
        for e in st.pop().link_edges:
            for v in e.verts:
                if v not in seen:seen.add(v);st.append(v)
    for v in seen:v.co+=V((0,0,-30))
    bm.to_mesh(o.data);bm.free()
for n,p,f,_ in CASES:
    o=obs[p].copy();o.data=obs[p].data.copy();obs[p].name=p+'_x';o.name=p;f(o);bpy.data.libraries.write(f'{D}/{n}.blend',{o});bpy.data.objects.remove(o);obs[p].name=p
run=lambda n,*a:subprocess.Popen([sys.executable,ROOT+f'/model/{"joints" if n=="poked_in" else "attach"}.py','--',*a,'--json',f'{D}/{n}.json'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
J=run('poked_in','--with',D+'/poked_in.blend');A=[run(n,'--with',f'{D}/{n}.blend') for n,*_ in CASES if n!='poked_in'];[r.wait() for r in A];run('good').wait();J.wait()
def key(n):return {(x['kind'],x['joint'],x['text']) if isinstance(x,dict) else (x[0],x[1],x[3]) for x in json.load(open(f'{D}/{n}.json'))['fail']}
good={k[:2] for k in key('good')}
for n,p,_,want in CASES:
    f=[k for k in key(n) if k[:2] not in good];ok=any(k[0]==want and p in str(k) for k in f);bad+=not ok;print('ok    ' if ok else 'MISSED',n,p,'|',' ; '.join(f'{k[0]} {k[1]}' for k in f[:4]))
sys.stdout.flush();os._exit(bool(bad))
