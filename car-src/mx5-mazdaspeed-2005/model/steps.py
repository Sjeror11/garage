"""Plays every step of every job of the app on the graph and the real shapes.
  ./b.sh model/steps.py -- APP [--add FOLDER ...] [--job NAME]
  STILL ON       a step takes a part off while a fastener that holds it is still in
  LEFT HANGING   after a step something is left on the car that nothing holds any more
  OFF TWICE, ON TWICE, NOT BACK   a part is taken off when it's off, fitted when it's on, or still off at the end
  BLOCKED        on its way off or on, along the path the app shows, a solid part catches on others that are on the car. Depth of each in cm, worst first,
                 and all of them added up, so that one more in the way shows. What it touches in its place doesn't count: sweep.py
Hoses and wires bend out of the way, so they aren't tested for BLOCKED. Exit code 1 on any failure."""
import os,sys,subprocess;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from check import *
import graph,glob
from mathutils import Matrix
from joints import open_file
import multiprocessing,sweep
CPUS=min(4,os.cpu_count() or 1)
def hung(c,on):
    """parts that a chain of holding joints ties to the body. Hoses hold nothing else"""
    if not hasattr(c,'holding'):
        w={k for k in list(c.of) if c.soft(k)}
        c.holding={k:{m for i in c.of[k] for m in [c.other(i,k)] if (c.holds(i) or i=='block') and not(k in w and m not in w)} for k in list(c.of)}
    up={'body'};st=['body']
    while st:
        new=(c.holding.get(st.pop(),set())&on)-up;up|=new;st+=new
    return up
def main():
    t0=time.time();add,r=graph.args(sys.argv[sys.argv.index('--')+1:]);app=r[0];only=r[r.index('--job')+1] if '--job' in r else None;out=WORK+'/steps.json'
    if subprocess.run(['node',ROOT+'/model/steps.mjs',app,out]).returncode:raise SystemExit('steps.mjs failed')
    use={o.name:o for o in load()}
    for f in [f for d in [ROOT+'/jobs/'+x for x in os.listdir(ROOT+'/jobs')]+add for f in glob.glob(d+'/x_*.blend')]:
        for k,o in open_file(f).items():
            use[k]=o
            if k not in bpy.context.scene.collection.objects:bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update();c=graph.Car(add,use);P={};F={}
    def part(k,at=None):
        """the part in its place, or where a pose holds it"""
        w=(k,at)
        if w not in P:P[w]=part(k).moved(at) if at else Part(use[k])
        return P[w]
    say=lambda kind,s,what,txt,d=0:F.setdefault((kind,s,what),(d,txt))
    soft={k for k,o in use.items() if o.get('role') in('line','clamp','fitting') or c.soft(k)}
    for job in json.load(open(out)):
        if only and not job['name'].startswith(only):continue
        on=set(use)-set(job['absent']);held={};had=set(on);free=on-hung(c,on)
        for s in job['steps']:
            off={n for n in s['removes'] if n in use};dead=off-on-set(s['fits'])
            if dead and not off&on:say('OFF TWICE',s['id'],s.get('part'),job['name'])
            for k in sorted(off&on):
                for i in c.of[k]:
                    b=c.by(i)[0];o=c.other(i,k)
                    if o not in on or o in off:continue
                    for x in (b if isinstance(b,list) else [])+([k_ for k_ in [o] if c.fastener(o) and c.type(i) in('thread','clamp') and not c.fastener(k)]):
                        if x in on and x not in off and any(y in on and y not in off for y in c.next(x)-{k}):say('STILL ON',s['id'],k,f'{x} still holds it ({job["name"]})')
            for x in s['fits']:
                if x in use and x in on and s['fits'] and all(y in on for y in s['fits']):say('ON TWICE',s['id'],s.get('part'),job['name'])
            new={n for n in s['fits'] if n in use};before=dict(held)
            for p in s['poses']:held.update({n:stance(p,[(q,at) for ns,at in s['was'] for q in [[part(k) for k in ns if k in use]] if q]) for n in p['nodes'] if n in use})
            mv=[n for n in dict.fromkeys(s['nodes']+s['with']) if n in on|new and n not in soft]
            if s.get('motion') and mv and (off&on or new):
                plan(s,[part(n,before.get(n)) for n in mv],[part(n,held.get(n)) for n in sorted((on|new)-off-set(mv)-soft-set(s['off']))],job['name'])
            on|={n for n in s['fits'] if n in use};on-=off          # what a step fits and removes is only shown during it
            for k in sorted(on-hung(c,on)-free-set(s['nodes']+s['with'])):say('LEFT HANGING',s['id'],k,job['name'])
            free|=on-hung(c,on)
        for k in sorted(had-on):say('NOT BACK','end',k,job['name'])
    blocked(say)
    n=defaultdict(int)
    for (k,s,w),(d,t) in sorted(F.items()):n[k]+=1;print(f'{k} | {s}: {w} | {d:.2f} | {t}')
    print('--',', '.join(f'{k} {v}' for k,v in sorted(n.items())) or 'no failures',f'| {time.time()-t0:.0f} s');sys.stdout.flush();os._exit(bool(F))
W=lambda v:V((v[0],-v[2],v[1]))*10                                     # app units to cm in car axes
TODO={}                                                                # {(parts that move, path, other part): (parts, path, other, step, part of the step, job)}: a fit along the path of the removal is the same test
def stance(p,was):
    """how a pose of the app holds its parts, as 16 numbers; None = in their place. was: the part that it was made for, and where that stood"""
    if not p.get('deg') and not any(p.get('move') or ()):return None
    a=W(p.get('pivot') or (0,0,0))
    for P,at in was:                                                   # the pivot follows its part, as in js/places.js
        a+=V((np.min([q.lo for q in P],0)+np.max([q.hi for q in P],0))/2)-W(at)
    M=Matrix.Translation(W(p.get('move') or (0,0,0))+a)@Matrix.Rotation(math.radians(p.get('deg') or 0),4,W(p.get('axis') or (0,1,0)).normalized())@Matrix.Translation(-a)
    return tuple(round(x,5) for r in M for x in r)
def plan(s,M,rest,job):
    """notes which parts a step has to get past"""
    m=s['motion']
    if m['kind'] in('pull','fit'):a=W(m['out'][0]);way=[tuple(a),tuple(a+W(m['out'][1]))]
    elif m['kind']=='turn' and m.get('lift') and s.get('axis'):way=[tuple(W(s['axis']).normalized()*(m['lift']*10))]
    else:return
    w=np.array([(0,0,0),*way]);a=np.min([p.lo for p in M],0)+w.min(0);b=np.max([p.hi for p in M],0)+w.max(0)
    for q in rest:
        if (q.lo<b).all() and (q.hi>a).all():TODO.setdefault((tuple((p.name,p.at) for p in M),str(np.round(w,2)),q.name,q.at),(M,way,q,s['id'],s.get('part'),job))
def one(k):
    M,way,q=TODO[k][:3];return max((sweep.catches(p,q,way) for p in M),key=lambda x:x[0])
def blocked(say):
    L=list(TODO);hit=defaultdict(list)
    with multiprocessing.get_context('fork').Pool(CPUS) as pool:
        for k,(d,at) in zip(L,pool.imap(one,L,8)):
            if d:hit[TODO[k][3:5]].append((d,TODO[k][2].name,at,TODO[k][5]))
    for (i,what),h in hit.items():h.sort(key=lambda x:-x[0]);say('BLOCKED',i,what,'catches on '+', '.join(f'{n} {d:.2f}'+(f' at {f3(at)}' if at is not None else '') for d,n,at,_ in h)+f' ({h[0][3]})',sum(x[0] for x in h))
if __name__=='__main__':main()
