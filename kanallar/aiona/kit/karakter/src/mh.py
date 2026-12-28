"""Parse MakeHuman CC0 data (base.obj, .target, rig) with numpy. Output: metres, Z up, facing +Y."""
import numpy as np, json, os, pathlib
D=str(pathlib.Path(__file__).resolve().parents[1]/'makehuman')+'/'
T=D+'targets/'
def load_base():
    V=[];F=[];G={};cur=None
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '): cur=l.split()[1]
        elif l.startswith('f '):
            G.setdefault(cur,[]).append(len(F)); f=[int(x.split('/')[0])-1 for x in l.split()[1:]]
            if len(f)==4 and f[3]==f[0]: f=f[:3]
            F.append(f)
    return np.array(V),F,G
def target(name):
    I=[];X=[]
    for l in open(T+name+'.target'):
        if l[0]=='#' or not l.strip(): continue
        s=l.split(); I.append(int(s[0])); X.append([float(a) for a in s[1:4]])
    return np.array(I,int),np.array(X).reshape(-1,3)
def conv(v): # MH (x right->left hand +x, y up, z fwd) dm -> blender
    v=np.asarray(v); return np.stack([-v[...,0],v[...,2],v[...,1]],-1)*0.1
KEEP=['root','spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head']
for s in '.L','.R':
    KEEP+=[b+s for b in ('clavicle','shoulder01','upperarm01','upperarm02','lowerarm01','lowerarm02','wrist','upperleg01','upperleg02','lowerleg01','lowerleg02','foot')]
    KEEP+=['finger%d-%d%s'%(i,j,s) for i in range(1,6) for j in range(1,4)]
class Human:
    def __init__(s,targets,height):
        V,s.F,s.G=load_base()
        for n,w in targets:
            i,x=target(n); V[i]+=w*x
        sk=json.load(open(D+'rigs/default.mhskel')); W=json.load(open(D+'rigs/default_weights.mhw'))['weights']
        body=sorted({v for f in s.G['body'] for v in s.F[f]})
        V=conv(V); zmin=V[body,2].min(); k=height/(V[body,2].max()-zmin); V[:,2]-=zmin; V*=k
        s.V=V; s.k=k; s.s=height/1.7; s.body=np.array(body)
        J={j:V[ids].mean(0) for j,ids in sk['joints'].items()}
        B=sk['bones']; s.par={}; s.head={}; s.tail={}
        def up(b):
            while b not in KEEP: b=B[b]['parent']
            return b
        for b in KEEP:
            s.head[b]=J[B[b]['head']]; s.tail[b]=J[B[b]['tail']]
            s.par[b]=up(B[b]['parent']) if B[b]['parent'] else None
        s.order=[]
        def rec(b):
            s.order.append(b); [rec(c) for c in KEEP if s.par[c]==b]
        rec('root')
        s.bi={b:i for i,b in enumerate(s.order)}
        M=np.zeros((len(V),len(s.order)))
        for b,l in W.items():
            if b not in B: continue
            a=np.array(l); M[a[:,0].astype(int),s.bi[up(b)]]+=a[:,1]
        s.W=M/np.maximum(M.sum(1,keepdims=True),1e-9); s.nw=M.sum(1)
    def verts(s,g): return np.array(sorted({v for f in s.G[g] for v in s.F[f]}))
