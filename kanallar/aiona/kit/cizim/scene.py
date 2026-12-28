from yollar import *
import bpy, math, sys, random
from mathutils import Vector
GL=False; D=bpy.data; A=3.4; RIB=.9; P=2*A+RIB; SPR=2.3; RISE=2.3; DG=A*math.sqrt(2); R=(DG*DG+RISE*RISE)/(2*RISE)
def vz(x,y): return math.sqrt(max(0,R*R-x*x-y*y))-(R-RISE)+SPR
CH=KIT+'/karakter/chars.blend'; TX=KIT+'/doku/'
def lin(h):
    h=h.lstrip('#'); return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))
def reset(w=720,h=1280,s=16):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'
    r.resolution_x,r.resolution_y=w,h; r.fps=24; r.use_persistent_data=True; r.image_settings.file_format='PNG'
    c=sc.cycles; c.device='CPU'; c.samples=s; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4; c.use_light_tree=True
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
    w_=D.worlds.new('W'); sc.world=w_; w_.use_nodes=True; return sc
def mat(name,tex,scale,rough=.55,bump=.5,tint=(1,1,1),coat=0,coord='UV'):
    m=D.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/scale,)*3
    l.new(tc.outputs[coord],mp.inputs[0])
    ic=n.new('ShaderNodeTexImage'); ic.image=D.images.load(TX+tex+'_c.png',check_existing=True); ih=n.new('ShaderNodeTexImage'); ih.image=D.images.load(TX+tex+'_h.png',check_existing=True); ih.image.colorspace_settings.name='Non-Color'
    for i in (ic,ih): l.new(mp.outputs[0],i.inputs[0])
    # large-scale patina
    ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=.7; ns.inputs['Detail'].default_value=5; geo=n.new('ShaderNodeNewGeometry'); l.new(geo.outputs['Position'],ns.inputs['Vector'])
    mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.7; mr.inputs[3].default_value=.72; mr.inputs[4].default_value=1.08; l.new(ns.outputs[0],mr.inputs[0])
    vm=n.new('ShaderNodeVectorMath'); vm.operation='SCALE'; l.new(ic.outputs[0],vm.inputs[0]); l.new(mr.outputs[0],vm.inputs['Scale'])
    v2=n.new('ShaderNodeVectorMath'); v2.operation='MULTIPLY'; v2.inputs[1].default_value=tint; l.new(vm.outputs[0],v2.inputs[0]); l.new(v2.outputs[0],b.inputs['Base Color'])
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.012; l.new(ih.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.12
    return m
def emis(name,col,st):
    m=D.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); e=n.new('ShaderNodeEmission'); o=n.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=st; m.node_tree.links.new(e.outputs[0],o.inputs[0]); return m
def plain(name,col,rough=.5,metal=0):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; return m
def mesh(name,v,f,uv,m,smooth=True):
    me=D.meshes.new(name); me.from_pydata(v,[],f); me.update(); u=me.uv_layers.new(name='UV')
    for lp in me.loops: u.data[lp.index].uv=uv[lp.vertex_index]
    me.materials.append(m)
    if smooth: me.shade_smooth()
    o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def inst(o,x,y,rz=0):
    k=D.objects.new(o.name+'_i',o.data); k.location=(x,y,0); k.rotation_euler[2]=rz; bpy.context.scene.collection.objects.link(k); return k
def light(kind,loc,e,col,size=.3,rot=None,sy=None,spot=None,cam=False):
    l=D.lights.new('L',kind); l.energy=e; l.color=col
    if kind=='AREA':
        l.size=size
        if sy: l.shape='RECTANGLE'; l.size_y=sy
    else: l.shadow_soft_size=size
    if spot: l.spot_size=math.radians(spot); l.spot_blend=.9
    o=D.objects.new('L',l); o.location=loc; 
    if rot is not None: o.rotation_euler=(Vector(rot)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    o.visible_camera=cam; o.visible_glossy=GL; bpy.context.scene.collection.objects.link(o); return o
def interior(past,nx=(-1,0,1),ny=(-2,-1,0,1,2)):
    """vaulted hall. past -> amber, else teal"""
    herr=mat('vault','herr',2.4,.42,.9,coat=.15); tile=mat('tile','tile',2.4,.42,.8,coat=.15); stone=mat('stone','stone',2.4,.5,.4); flo=mat('floor','floor',4.8,.22,.12,coat=.35); flo.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.24
    N=64; v=[];uv=[];f=[]
    for j in range(N+1):
        for i in range(N+1):
            x=-A+2*A*i/N; y=-A+2*A*j/N; v.append((x,y,vz(x,y))); uv.append(((x+y)*.7071,(x-y)*.7071))
    for j in range(N):
        for i in range(N): a=j*(N+1)+i; f.append((a,a+N+1,a+N+2,a+1))
    vault=mesh('vault',v,f,uv,herr)
    # rib spanning in x direction, sits at y in[-RIB/2,RIB/2]
    v=[];uv=[];f=[]; dz=.13; sec=[(-RIB/2,.35),(-RIB/2,-dz+.03),(-RIB/2+.03,-dz),(RIB/2-.03,-dz),(RIB/2,-dz+.03),(RIB/2,.35)]
    s=0; M=64; X=P/2; pr=None
    for i in range(M+1):
        x=-X+2*X*i/M; z=vz(min(abs(x),A),A); 
        if pr: s+=math.hypot(x-pr[0],z-pr[1])
        pr=(x,z); q=0
        for k,(yy,zz) in enumerate(sec):
            v.append((x,yy,z+zz)); q=[-.5,-.03,0,.84,.87,1.3][k]; uv.append((s,q))
    K=len(sec)
    for i in range(M):
        for k in range(K-1): a=i*K+k; f.append((a,a+1,a+K+1,a+K))
    rib=mesh('rib',v,f,uv,tile,False)
    # pier: chamfered plan
    def ring(ap,hw):
        pts=[]
        for q in range(4):
            t=math.radians(45+90*q); n=(math.cos(t),math.sin(t)); tt=(-n[1],n[0])
            for sg in (-1,1): pts.append((n[0]*ap+tt[0]*hw*sg,n[1]*ap+tt[1]*hw*sg))
        return pts
    def prism(name,prof,m):
        v=[];uv=[];f=[]
        for q in range(8):
            for (z0,ap0,hw0),(z1,ap1,hw1) in zip(prof,prof[1:]):
                r0=ring(ap0,hw0); r1=ring(ap1,hw1); a=r0[q];b=r0[(q+1)%8];c=r1[(q+1)%8];d=r1[q]; L=math.hypot(b[0]-a[0],b[1]-a[1]); n=len(v)
                v+= [(*a,z0),(*b,z0),(*c,z1),(*d,z1)]; w0=-L/2+ (0 if q%2 else .15); uv+=[(w0,z0),(w0+L,z0),(w0+L,z1+(ap0-ap1)),(w0,z1+(ap0-ap1))]; f.append((n,n+1,n+2,n+3))
        return mesh(name,v,f,uv,m,False)
    base=plain('base',(.035,.045,.045) if not past else (.05,.035,.025),.25)
    pier=prism('pier',[(.0,.95,.65),(3.3,.95,.65)],tile)
    bs=prism('pbase',[(0,1.0,.67),(.26,1.0,.67),(.30,.955,.652)],base)
    cap=prism('pcap',[(2.18,.951,.65),(2.2,.985,.662),(2.27,1.0,.67),(2.3,.951,.65)],stone)
    brass=plain('brass',(.55,.33,.10),.3,1); wc=lin('#FFB45A') if past else lin('#BFE3EC')
    bulb=emis('bulb',wc if past else lin('#FFE2B8'),14 if past else 7)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.034,segments=16,ring_count=10); bs0=bpy.context.object; bs0.data.materials.append(bulb); bs0.data.shade_smooth()
    bpy.ops.mesh.primitive_cone_add(radius1=.045,radius2=.03,depth=.05,vertices=20); bc0=bpy.context.object; bc0.data.materials.append(brass)
    xs=[i*P for i in nx]; ys=[j*P for j in ny]
    for x in xs:
        for y in ys: inst(vault,x,y)
    ex=[(i+.5)*P for i in range(min(nx)-1,max(nx)+1)]; ey=[(j+.5)*P for j in range(min(ny)-1,max(ny)+1)]
    for x in xs:
        for y in ey: inst(rib,x,y)
    for x in ex:
        for y in ys: inst(rib,x,y,math.pi/2)
    for x in ex:
        for y in ey:
            for o in (pier,bs,cap): inst(o,x,y)
    def bulbs(cx,cy,ax):
        for k in range(-5,6):
            t=k*.47; z=vz(t,A)-.13
            for g in (0,):
                p=(cx+t,cy,z) if ax==0 else (cx,cy+t,z)
                for src,dz in ((bc0,-.02),(bs0,-.065)):
                    o=D.objects.new('b',src.data); o.location=(p[0],p[1],p[2]+dz); bpy.context.scene.collection.objects.link(o)
                    if src is bs0: o.visible_diffuse=False; o.visible_glossy=True
    for x in xs:
        for y in ey: bulbs(x,y,0)
    for x in ex:
        for y in ys: bulbs(x,y,1)
    for o in (vault,rib,pier,bs,cap,bs0,bc0): o.hide_render=True
    G=40; mesh('floor',[(-G,-G,0),(G,-G,0),(G,G,0),(-G,G,0)],[(0,1,2,3)],[(-G,-G),(G,-G),(G,G),(-G,G)],flo)
    return dict(xs=xs,ys=ys,ex=ex,ey=ey)
def light_interior(past,g,key=1.0):
    W=bpy.context.scene.world.node_tree.nodes['Background']; W.inputs[0].default_value=(*(lin('#5a3a18') if past else lin('#16333d')),1); W.inputs[1].default_value=.25 if past else .35
    c=lin('#FFB055') if past else lin('#8FC4D2'); w=lin('#FFC98A') if past else lin('#D6E4E4'); Ls=[]
    for x in g['xs']:
        for y in g['ys']:
            main=(x==0); far=1 if y==0 else (.75 if past else .5)
            Ls.append(light('AREA',(x,y,2.35),(75 if past else 34)*key*far*(1 if main else .5),c,1.6,(x,y,9)))      # vault wash
            Ls.append(light('AREA',(x,y,3.9),(85 if past else 36)*key*far*(1 if main else .4),c,1.0,(x,y,0)))
    # small warm accents from rib bulbs over the hero piers
    for sx in (-1,1):
        for sy in (-1,1):
            Ls.append(light('SPOT',(sx*1.35,sy*1.35,3.7),(120 if past else 105)*key,w,.12,(sx*2.95,sy*2.95,1.1),spot=62))
    return Ls
def char(name,d=None,corner=(-1,1),loc=None,rz=0,phase=0):
    with D.libraries.load(CH) as (a,b): b.collections=[name]
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); r=c.objects[name]
    if loc is None:
        q=P/2*math.sqrt(2)-.95-.45-(d or 0); u=Vector((corner[0],corner[1])).normalized(); loc=(u.x*q,u.y*q,0); rz=math.atan2(u.y,u.x)-math.pi/2
    r.location=loc; r.rotation_euler[2]=rz; r['phase']=phase; r.update_tag(); return r
def camera(k0,k1,f0,f1,lens=26,dof=None,fstop=2.8):
    c=D.cameras.new('C'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=lens; o=D.objects.new('C',c); bpy.context.scene.collection.objects.link(o); t=D.objects.new('T',None); bpy.context.scene.collection.objects.link(t)
    q=o.constraints.new('TRACK_TO'); q.target=t; q.track_axis='TRACK_NEGATIVE_Z'; q.up_axis='UP_Y'
    for fr,(p,tg) in ((f0,k0),(f1,k1)): o.location=p; o.keyframe_insert('location',frame=fr); t.location=tg; t.keyframe_insert('location',frame=fr)
    if dof: c.dof.use_dof=True; c.dof.focus_object=dof; c.dof.aperture_fstop=fstop
    bpy.context.scene.camera=o; return o
import numpy as np
def needles(name,centers,dirs,n_per,L,mcol,seed=1):
    """evergreen: thin blades around points"""
    r=np.random.default_rng(seed); C=np.repeat(np.array(centers),n_per,0); Dn=np.repeat(np.array(dirs),n_per,0)
    d=Dn*.8+r.normal(0,.75,C.shape); d/=np.linalg.norm(d,axis=1)[:,None]; s=np.cross(d,r.normal(0,1,C.shape)); s/=np.linalg.norm(s,axis=1)[:,None]
    l=L*r.uniform(.6,1.2,len(C))[:,None]; c=C+r.normal(0,L*.35,C.shape); w=L*.05
    v=np.stack([c-s*w,c+s*w,c+d*l],1).reshape(-1,3); f=np.arange(len(v)).reshape(-1,3)
    me=D.meshes.new(name); me.from_pydata(v.tolist(),[],f.tolist()); me.materials.append(mcol); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def festive(past,tree_y=9.4,garland=(-P/2,P/2)):
    r=np.random.default_rng(5); g=plain('fir',(.018,.05,.028),.6)
    H=2.9; cs=[];ds=[]
    for i in range(2600):
        h=r.uniform(0,1)**1.25; tier=.75+.25*((1-(h*7)%1)); rad=(1-h)*.98*tier*r.uniform(.55,1)**.5; a=r.uniform(0,6.283)
        cs.append((rad*math.cos(a),tree_y+rad*math.sin(a),.35+h*H)); ds.append((math.cos(a),math.sin(a),-.25))
    needles('tree',cs,ds,26,.10,g)
    cols=[lin('#FFC36B')] if not past else [lin('#FFC36B'),lin('#FF9A4A'),lin('#FFE0A8')]
    ms=[emis('tl%d'%i,c,22) for i,c in enumerate(cols)]; protos={}
    def dot(p,rad,m):
        k=m.name
        if k not in protos:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=10,ring_count=6,location=(0,0,-50)); q=bpy.context.object; q.data.materials.append(m); q.data.shade_smooth(); protos[k]=q
        o=D.objects.new('dot',protos[k].data); o.location=p; o.scale=(rad,)*3; o.visible_diffuse=False; bpy.context.scene.collection.objects.link(o)
    for i in range(90):
        h=r.uniform(0,.97); a=r.uniform(-3.14,0); rad=(1-h)*.93; dot((rad*math.cos(a),tree_y+rad*math.sin(a),.35+h*H),.024 if not past else .034,ms[i%len(ms)])
    dot((0,tree_y,.35+H+.1),.09,ms[0])
    light('POINT',(0,tree_y-1.5,1.6),90 if past else 80,lin('#FFB866'),.5)
    for y0 in garland:
        cs=[];ds=[]
        for i in range(700):
            t=(i/699*2-1)*2.75; z=vz(abs(t),A)-.05; yy=y0-RIB/2-.05
            cs.append((t,yy+r.uniform(-.03,.03),z+r.uniform(-.06,.06))); ds.append((r.uniform(-.6,.6),-1,-.4))
        needles('gar',cs,ds,26,.09,g,int(y0*10)+99)
        for i in range(30):
            t=(i/29*2-1)*2.7; dot((t,y0-RIB/2-.13,vz(abs(t),A)-.05+r.uniform(-.05,.05)),.013,ms[i%len(ms)])
def endglow(past,y=P*2.5+1.2):
    c=lin('#FFC27A') if past else lin('#7FC0CF')
    m=emis('end',c,1); n=m.node_tree.nodes; l=m.node_tree.links; tc=n.new('ShaderNodeTexCoord'); g=n.new('ShaderNodeTexGradient'); g.gradient_type='SPHERICAL'; mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.16,.16,.16); l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],g.inputs[0])
    mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=2.6 if past else 1.9; l.new(g.outputs[0],mu.inputs[0]); l.new(mu.outputs[0],n['Emission'].inputs[1])
    bpy.ops.mesh.primitive_plane_add(size=16,location=(0,y,1.6),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.data.materials.append(m); return o
def cheap():
    for m in D.materials:
        try: m.cycles.emission_sampling='NONE'
        except Exception: pass
