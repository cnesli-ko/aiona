import pathlib
"""Episode 2 sets: the foot of the Eiffel Tower (today, snow) and the radio room under the Champ de Mars (1909)."""
import sys; sys.path.insert(0,str(next(p for p in pathlib.Path(__file__).resolve().parents if (p/'kit').is_dir())/'kit/cizim')); from scene import *; import scene, numpy as np
FONT=str(pathlib.Path(__file__).with_name('HomemadeApple-Regular.ttf'))
def fog(m,col,dist,mx=.96,p=1.3):
    """distance haze inside the material: keeps depth clean for the 24 fps reprojection"""
    n=m.node_tree.nodes; l=m.node_tree.links; o=next(x for x in n if x.type=='OUTPUT_MATERIAL'); s=o.inputs[0].links[0].from_socket
    c=n.new('ShaderNodeCameraData'); a=n.new('ShaderNodeMath'); a.operation='DIVIDE'; a.inputs[1].default_value=dist; l.new(c.outputs['View Distance'],a.inputs[0])
    b=n.new('ShaderNodeMath'); b.operation='POWER'; b.inputs[1].default_value=p; l.new(a.outputs[0],b.inputs[0]); q=n.new('ShaderNodeMath'); q.operation='MULTIPLY'; q.inputs[1].default_value=-1; l.new(b.outputs[0],q.inputs[0])
    e=n.new('ShaderNodeMath'); e.operation='EXPONENT'; l.new(q.outputs[0],e.inputs[0]); f=n.new('ShaderNodeMath'); f.operation='SUBTRACT'; f.inputs[0].default_value=1; l.new(e.outputs[0],f.inputs[1]); g=n.new('ShaderNodeMath'); g.operation='MULTIPLY'; g.inputs[1].default_value=mx; l.new(f.outputs[0],g.inputs[0])
    em=n.new('ShaderNodeEmission'); em.inputs[0].default_value=(*col,1); mix=n.new('ShaderNodeMixShader'); l.new(g.outputs[0],mix.inputs[0]); l.new(s,mix.inputs[1]); l.new(em.outputs[0],mix.inputs[2]); l.new(mix.outputs[0],o.inputs[0]); return m
# ---------- lattice
BX=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],float)*.5
BF=np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
class Iron:
    def __init__(s): s.S=[]
    def bar(s,p,q,w,d=None): s.S.append((*p,*q,w,d or w))
    def lace(s,p,q,w,n,t,nrm):
        """riveted lattice girder: two flats and a zigzag, w wide in the plane with normal nrm"""
        p,q=np.array(p,float),np.array(q,float); u=(q-p)/np.linalg.norm(q-p); v=np.cross(u,nrm); v/=np.linalg.norm(v); a=v*w/2
        s.bar(p+a,q+a,t,t); s.bar(p-a,q-a,t,t)
        for i in range(n):
            c,d=p+(q-p)*i/n,p+(q-p)*(i+1)/n; g=1 if i%2 else -1; s.bar(c+a*g,d-a*g,t*.6,t*.6)
    def build(s,name,m):
        A=np.array(s.S); p,q=A[:,:3],A[:,3:6]; d=q-p; L=np.linalg.norm(d,axis=1); u=d/L[:,None]; ref=np.where(np.abs(u[:,2:3])>.92,np.array([[0,1.,0]]),np.array([[0,0,1.]])); v=np.cross(u,ref); v/=np.linalg.norm(v,axis=1)[:,None]; w=np.cross(u,v)
        c=(p+q)/2; V=c[:,None]+BX[None,:,0:1]*v[:,None]*A[:,6,None,None]+BX[None,:,1:2]*w[:,None]*A[:,7,None,None]+BX[None,:,2:3]*u[:,None]*(L[:,None,None]); F=(BF[None]+np.arange(len(A))[:,None,None]*8).reshape(-1,4)
        me=D.meshes.new(name); me.vertices.add(V.size//3); me.vertices.foreach_set('co',V.reshape(-1)); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.reshape(-1)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4)); me.update(calc_edges=True); me.materials.append(m)
        o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); print(name,len(A),'bars'); return o
ZP=[0,20,40,57.6,80,115.7,150,190,230,276]; OUT=[62.5,51.5,41.8,34.5,27.0,18.6,13.2,9.2,6.8,5.2]; LEG=[25,21.5,18.2,15.8,13.6,10.6,10.0,8.4,6.6,5.2]
hw=lambda z:float(np.interp(z,ZP,OUT)); lw=lambda z:float(np.interp(z,ZP,LEG))
def tower(m,detail=1):
    I=Iron(); X=np.array([1,0,0.]); Y=np.array([0,1.,0])
    def leg(sx,sy,z0,z1,n,g):
        zs=np.linspace(z0,z1,n+1); cor=lambda z:[np.array([sx*a,sy*b,z]) for a,b in ((hw(z),hw(z)),(hw(z)-lw(z),hw(z)),(hw(z)-lw(z),hw(z)-lw(z)),(hw(z),hw(z)-lw(z)))]
        for a,b in zip(zs,zs[1:]):
            A,B=cor(a),cor(b)
            for k in range(4):
                I.bar(A[k],B[k],1.25*g); P,Q,R_,S_=A[k],A[(k+1)%4],B[k],B[(k+1)%4]; nr=(Y if k in(0,2) else X); w=1.15*g; h=max(5,int(np.linalg.norm(S_-P)/1.7))
                for p,q in ((P,S_),(Q,R_)): I.lace(p,q,w,h if detail else 4,.17*g,nr)
                I.lace(R_,S_,1.0*g,h-2 if detail else 4,.17*g,nr)
    for sx in(-1,1):
        for sy in(-1,1): leg(sx,sy,3,53,4,1); leg(sx,sy,61,111,6,.72)
    # upper pylon: one tapering shaft
    zs=np.r_[118,np.linspace(127,272,17)]
    for a,b in zip(zs,zs[1:]):
        for k in range(4):
            c=[(1,1),(-1,1),(-1,-1),(1,-1)]; P,Q=[np.array([hw(a)*u,hw(a)*v,a]) for u,v in (c[k],c[(k+1)%4])]; R_,S_=[np.array([hw(b)*u,hw(b)*v,b]) for u,v in (c[k],c[(k+1)%4])]; I.bar(P,R_,1.0); nr=Y if k in(0,2) else X
            M0,M1=(P+Q)/2,(R_+S_)/2; I.bar(M0,M1,.5)
            for p,q in ((P,M1),(M0,R_),(M0,S_),(Q,M1)): I.lace(p,q,.6,6,.11,nr)
            I.bar(R_,S_,.5)
    def floor(z,h,over,cell):
        r=hw(z)+over
        for ax in range(4):
            c=[(1,1),(-1,1),(-1,-1),(1,-1)]; P,Q=[np.array([r*u,r*v,z]) for u,v in (c[ax],c[(ax+1)%4])]; n=int(2*r/cell); up=np.array([0,0,h])
            I.bar(P,Q,.8); I.bar(P+up,Q+up,1.0); I.bar(P+up*1.5,Q+up*1.5,.22); 
            for i in range(n):
                a,b=P+(Q-P)*i/n,P+(Q-P)*(i+1)/n; I.bar(a,b+up,.22); I.bar(b,a+up,.22); I.bar(a,a+up*1.5,.26)
            ri=hw(z)-lw(z)      # inner ring
            P2,Q2=[np.array([ri*u,ri*v,z]) for u,v in (c[ax],c[(ax+1)%4])]; I.bar(P2,Q2,.8); I.bar(P2+up,Q2+up,.8)
            for i in range(max(3,n//2)): a,b=P2+(Q2-P2)*i/max(3,n//2),P2+(Q2-P2)*(i+1)/max(3,n//2); I.bar(a,b+up,.25); I.bar(b,a+up,.25)
        for i in range(-6,7): 
            y=i/6.5*r; 
            if abs(y)>hw(z)-lw(z): I.bar((-r,y,z),(r,y,z),.45); I.bar((y,-r,z),(y,r,z),.45)
    floor(53,5.2,1.6,2.6); floor(111,3.8,1.4,1.9); floor(272,3,1.6,1.2)
    # arches
    for k in range(4):
        th=k*math.pi/2; Rz=np.array([[math.cos(th),-math.sin(th),0],[math.sin(th),math.cos(th),0],[0,0,1]])
        n=44; r=39.; z0=11.5
        def pt(a,rr): 
            x,z=rr*math.cos(a),z0+rr*math.sin(a)*.98; y=-hw(z)+.4; return Rz@np.array([x,y,z])
        A_=[math.pi*i/n for i in range(n+1)]; nr=Rz@Y
        for a,b in zip(A_,A_[1:]):
            for rr,w in ((r,.75),(r-3.1,.75),(r-1.0,.22)): I.bar(pt(a,rr),pt(b,rr),w)
            I.bar(pt(a,r),pt(b,r-3.1),.24); I.bar(pt(b,r),pt(a,r-3.1),.24); I.bar(pt(a,r),pt(a,r-3.1),.3)
            m_=(a+b)/2; tz=52.6; c0=pt(m_,r); 
            if c0[2]<tz and abs(r*math.cos(m_))<30: t_=np.array([c0[0],c0[1],tz]); t_[:2]*= (hw(tz)-.4)/max(1e-6,hw(c0[2])-.4) if False else 1; I.bar(c0,t_,.22)
    I.bar((0,0,276),(0,0,300),1.6); 
    return I.build('tower',m)
def piers(m):
    for sx in(-1,1):
        for sy in(-1,1):
            for a in(0,1):
                for b in(0,1):
                    x=sx*(62.5-25*a+(1.2 if a else -1.2)*0); y=sy*(62.5-25*b); bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=6.2,radius2=3.3,depth=4.2,location=(x,y,2.1),rotation=(0,0,math.pi/4)); bpy.context.object.data.materials.append(m)
def snowmat(col):
    m=plain('snow',col,.75); n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; g=n.new('ShaderNodeNewGeometry')
    a=n.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=.35; a.inputs['Detail'].default_value=8; l.new(g.outputs['Position'],a.inputs['Vector'])
    c=n.new('ShaderNodeTexNoise'); c.inputs['Scale'].default_value=7; c.inputs['Detail'].default_value=6; l.new(g.outputs['Position'],c.inputs['Vector'])
    ad=n.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=4; l.new(a.outputs[0],ad.inputs[0]); l.new(c.outputs[0],ad.inputs[2])
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.7; bp.inputs['Distance'].default_value=.10; l.new(ad.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.40; r.color_ramp.elements[1].position=.56; r.color_ramp.elements[0].color=(*[x*(.42 if col[0]<.9 else .66) for x in col],1); r.color_ramp.elements[1].color=(*col,1); l.new(a.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color']); return m
def sky(top,hor,st,p=.55):
    w=bpy.context.scene.world.node_tree; n=w.nodes; l=w.links; b=n['Background']; b.inputs[1].default_value=st; tc=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'],s.inputs[0]); r=n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='EASE'; e=r.color_ramp.elements; e[0].color=(*hor,1); e[0].position=.0; e[1].color=(*top,1); e[1].position=p; l.new(s.outputs[2],r.inputs[0]); l.new(r.outputs[0],b.inputs[0])
def esplanade(past=False,lamps=True):
    """under the tower: X right, the axis runs along +Y"""
    hz=lin('#2b5a66') if not past else lin('#7a4a1c'); tp=lin('#081c24') if not past else lin('#1b0f08'); fg=tuple(x*1.0 for x in hz)
    iron=plain('iron',(.115,.075,.05) if not past else (.16,.075,.035),.55,.25); fog(iron,fg,680 if not past else 330,.9); st=plain('pier',(.30,.31,.30),.8); fog(st,fg,330); sn=snowmat((.62,.68,.72) if not past else (.95,.90,.80)); fog(sn,fg,260)
    tower(iron); piers(st); G=700; mesh('ground',[(-G,-G,0),(G,-G,0),(G,G,0),(-G,G,0)],[(0,1,2,3)],[(0,0)]*4,sn)
    sky(tp,hz,1.0)
    warm=lin('#FFC27A'); tr=plain('tree',(.02,.03,.03),.9); fog(tr,fg,200)
    # clipped tree rows on both sides, lamps, far city
    r=np.random.default_rng(3); I=Iron()
    for sx in(-1,1):
        for y in np.arange(70,330,9.):
            x=sx*(34+r.uniform(-1,1)); h=r.uniform(8,10); I.bar((x,y,0),(x,y,h*.5),.35)
            for k in range(46): a=r.uniform(0,6.28); e=r.uniform(.5,3.6); z=r.uniform(.5,1)*h; I.bar((x,y,h*r.uniform(.35,.55)),(x+e*math.cos(a),y+e*math.sin(a),z),.07)
        for k in range(60): bw=r.uniform(12,24); x=sx*(20+k*9+r.uniform(0,6)); 
    I.build('trees',tr)
    if lamps:
        bm=emis('lampbulb',warm,38 if not past else 30); pm=plain('post',(.02,.03,.03),.5); J=Iron()
        for sx in(-1,1):
            for y in (-112,-90,-66,-40,-14,14,40,70,100,130,165,200,240,280):
                x=sx*9.5; J.bar((x,y,0),(x,y,4.0),.11); J.bar((x,y,0),(x,y,.8),.26); J.bar((x-.28,y,4.0),(x+.28,y,4.0),.06)
                bpy.ops.mesh.primitive_uv_sphere_add(radius=.24,location=(x,y,4.28),segments=20,ring_count=12); o=bpy.context.object; o.data.materials.append(bm); o.visible_diffuse=False
                if y<150: light('POINT',(x,y,4.0),900 if not past else 1100,warm,.25)
        J.build('posts',pm)
    for sx in(-1,1):          # soft uplight on the iron
        for sy in(-1,1): light('SPOT',(sx*30,sy*30-8,1),190000 if not past else 260000,warm if past else lin('#D9C7A6'),2.5,(sx*42,sy*42,45),spot=75)
    light('AREA',(0,-40,1.5),52000 if not past else 90000,lin('#FFD9A8'),30,(0,-30,90)); light('AREA',(-160,-190,190),(900000 if not past else 300000),lin('#9CCBDA') if not past else lin('#FFB56A'),60,(0,0,40))
    for z,e in((62,170000),(118,150000),(170,120000),(225,90000)):
        for sx,sy in((-1,-1),(1,-1),(0,1)): light('SPOT',(sx*hw(z)*1.5,sy*hw(z)*1.5-6,z-14),e*(1 if not past else .8),lin('#FFD9A0'),2,(0,0,z+42),spot=80)
def far(cam,d=1500): cam.data.clip_end=d; cam.data.clip_start=.05
# ---------- the radio room
def bx(sx,sy,sz,loc,m,b=.008,rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=(0,0,rz)); o=bpy.context.object; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(scale=True,location=False,rotation=False); o.data.materials.append(m); q=o.modifiers.new('b','BEVEL'); q.width=b; q.segments=3; return o
def cyl(r,h,loc,m,rot=(0,0,0),v=40):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=loc,rotation=rot,vertices=v); o=bpy.context.object; o.data.materials.append(m); q=o.modifiers.new('b','BEVEL'); q.width=min(r,h)*.12; q.segments=2; o.data.shade_smooth(); return o
def wire(pts,r,m,name='wire'):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=3; s=cu.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for p,q in zip(s.bezier_points,pts): p.co=q; p.handle_left_type=p.handle_right_type='AUTO'
    cu.materials.append(m); o=D.objects.new(name,cu); bpy.context.scene.collection.objects.link(o); return o
def coil(c,r,L,turns,rr,m,ax=0):
    cu=D.curves.new('coil','CURVE'); cu.dimensions='3D'; cu.bevel_depth=rr; cu.bevel_resolution=2; s=cu.splines.new('POLY'); n=turns*20; s.points.add(n)
    for i,p in enumerate(s.points):
        a=6.2832*i/20; t=(i/n-.5)*L; v=(t,r*math.cos(a),r*math.sin(a)) if ax==0 else (r*math.cos(a),r*math.sin(a),t); p.co=(c[0]+v[0],c[1]+v[1],c[2]+v[2],1)
    cu.materials.append(m); o=D.objects.new('coil',cu); bpy.context.scene.collection.objects.link(o); return o
GAP=(-.95,2.42,1.62)       # spark gap position (world), the light that answers the morse
def room(emile=True):
    """barrel vault 3.6 m wide, brick below, end wall at y=2.75 with the marble switchboard"""
    brick=mat('rb','tile',2.4,.75,.8,(.95,.62,.45)); st=mat('rs','stone',2.4,.7,.5,(1.0,.86,.68)); flo=mat('rf','floor',2.0,.45,.3,(.55,.42,.32),coat=.1); wood=plain('wood',(.12,.052,.02),.38); br=plain('brass',(.62,.36,.11),.25,1); cu_=plain('copper',(.68,.25,.10),.28,1); blk=plain('ebon',(.012,.011,.010),.35); mar=mat('marble','stone',1.2,.2,.05,(1.1,1.0,.86),coat=.3); pap=plain('paper',(.62,.52,.36),.9); glass=emis('filament',lin('#FFB357'),26); gl2=emis('filsoft',lin('#FF9A3C'),5)
    W2,HS,Yb,Yf=1.8,1.55,2.75,-6.
    N=40; v=[];uv=[];f=[]; prof=[(-W2,0),(-W2,HS)]+[(-W2*math.cos(math.pi*i/N),HS+W2*.72*math.sin(math.pi*i/N)) for i in range(1,N)]+[(W2,HS),(W2,0)]; s=0; ps=None
    for p in prof:
        if ps: s+=math.hypot(p[0]-ps[0],p[1]-ps[1])
        ps=p
        for y in(Yf,Yb): v.append((p[0],y,p[1])); uv.append((y,s))
    f=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]; mesh('vault',v,f,uv,brick,False)
    mesh('end',[(-2,Yb,0),(2,Yb,0),(2,Yb,3.2),(-2,Yb,3.2)],[(0,1,2,3)],[(-2,0),(2,0),(2,3.2),(-2,3.2)],brick); mesh('fl',[(-2,Yf,0),(2,Yf,0),(2,Yb,0),(-2,Yb,0)],[(0,1,2,3)],[(-2,Yf),(2,Yf),(2,Yb),(-2,Yb)],flo)
    for y in(-4.2,-1.9,.4): # stone ribs
        v=[];uv=[];f=[]
        for i,p in enumerate(prof):
            for dy,ins in((-.16,0),(-.16,.09),(.16,.09),(.16,0)): c=(0,HS*.75); k=1-ins/1.8; v.append((p[0]*k,y+dy,p[1] if p[1]<HS else HS+(p[1]-HS)*k)); uv.append((i*.14,dy+ins))
        for i in range(len(prof)-1):
            for k in range(3): a=i*4+k; f.append((a,a+1,a+5,a+4))
        mesh('rib',v,f,uv,st,False)
    # benches along both walls + end wall
    for sx in(-1,1): 
        bx(.62,3.3,.05,(sx*1.47,1.05,.86),wood,.012); bx(.56,3.2,.10,(sx*1.49,1.05,.79),wood)
        for y in(-.5,1,2.5): bx(.07,.07,.76,(sx*1.22,y,.38),wood)
    # end wall: marble board, centred arch above it
    bx(1.0,.05,1.0,(-.95+.0,Yb-.06,1.62),wood,.012); bx(.90,.05,.90,(-.95,Yb-.10,1.62),mar,.01)
    for x,z,r in((-1.20,1.90,.10),(-.70,1.90,.10),(-.95,1.95,.075)):
        cyl(r,.05,(x,Yb-.14,z),br,(math.pi/2,0,0)); cyl(r*.86,.052,(x,Yb-.145,z),pap,(math.pi/2,0,0)); a=1.9+x*2; bx(.006,.004,r*1.3,(x+.2*r*math.cos(a),Yb-.176,z-.1*r),blk,.001).rotation_euler[1]=a-1.4
    for x in(-1.25,-1.1,-.8,-.65): bx(.022,.03,.16,(x,Yb-.17,1.36),cu_,.004); cyl(.02,.09,(x,Yb-.24,1.44),blk,(math.pi/2,0,0)); cyl(.022,.02,(x,Yb-.14,1.26),br,(math.pi/2,0,0))
    # spark gap: two brass balls on ebonite pillars
    gx,gy,gz=GAP
    for sg in(-1,1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.036,location=(gx+sg*.048,gy,gz),segments=32,ring_count=16); o=bpy.context.object; o.data.materials.append(br); o.data.shade_smooth(); cyl(.010,.16,(gx+sg*.13,gy,gz),br,(0,math.pi/2,0)); cyl(.018,.24,(gx+sg*.19,gy+.12,gz),blk,(math.pi/2,0,0))
    # right side of the end wall is where Emile leans: receiver box with horn cord
    bx(.36,.12,.46,(.98,Yb-.06,1.86),wood,.012); cyl(.06,.05,(.98,Yb-.14,1.95),br,(math.pi/2,0,0)); cyl(.028,.06,(.90,Yb-.14,1.76),blk,(math.pi/2,0,0)); cyl(.028,.06,(1.06,Yb-.14,1.76),blk,(math.pi/2,0,0))
    # aerial lead: copper wires up through the crown
    for k in range(6): x=-.125+k*.05; wire([(x*1.0,Yb-.10,2.80),(x*1.6,Yb-.12,2.45),(-.95+x*3,Yb-.14,2.12)],.0055,cu_)
    cyl(.17,.06,(0,Yb-.03,2.62),br,(math.pi/2,0,0)); 
    # benches: coils, jars, batteries, books
    coil((-1.45,1.75,1.10),.15,.5,34,.0055,cu_,0); 
    for q in(-.27,.27): cyl(.17,.025,(-1.45+q,1.75,1.08),wood,(0,math.pi/2,0))
    coil((1.45,1.55,1.16),.13,.42,30,.0055,cu_,1); cyl(.165,.03,(1.45,1.55,.90),wood); cyl(.165,.03,(1.45,1.55,1.40),wood)
    jar=D.materials.new('jar'); jar.use_nodes=True; b=jar.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.55,.50,.36,1); b.inputs['Roughness'].default_value=.06; b.inputs['Transmission Weight'].default_value=.55; b.inputs['Coat Weight'].default_value=.6
    for i in range(6): y=-.42+i*.21; cyl(.075,.26,(-1.55,y,1.02),jar); cyl(.077,.13,(-1.55,y,.965),cu_); cyl(.012,.12,(-1.55,y,1.2),br)
    for i in range(5): y=-.4+i*.2; bx(.17,.15,.20,(1.55,y,.99),wood); cyl(.014,.04,(1.51,y,1.105),br); cyl(.014,.04,(1.59,y,1.105),br)
    for i,(h,w) in enumerate([(.24,.035),(.21,.05),(.26,.03),(.22,.045)]): bx(.17,w,h,(1.55,.72+i*.052,.89+h/2),plain('bk%d'%i,[(.10,.03,.02),(.05,.05,.035),(.16,.10,.04),(.06,.025,.02)][i],.7),.004)
    # shelf lamps: two enamel pendants on the axis + bulbs
    en=plain('enamel',(.03,.045,.04),.3)
    for y in(-3.0,-.7,1.45):
        cyl(.007,.42,(0,y,2.62),blk); bpy.ops.mesh.primitive_cone_add(radius1=.21,radius2=.045,depth=.12,location=(0,y,2.40),vertices=48,end_fill_type='NOTHING'); o=bpy.context.object; o.data.materials.append(en); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.006; o.data.shade_smooth()
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.045,location=(0,y,2.34)); o=bpy.context.object; o.data.materials.append(glass); o.visible_diffuse=False; light('SPOT',(0,y,2.33),150,lin('#FFBE74'),.05,(0,y,0),spot=140); light('POINT',(0,y,2.2),12,lin('#FFB868'),.1)
    # small new year's sprig and calendar leaf: 31 decembre
    bx(.20,.008,.27,(-.16,Yb-.01,1.78),pap,.002)
    def txt(t,size,loc,rot,font=None,m=blk,al='CENTER'):
        c=D.curves.new('t','FONT'); c.body=t; c.size=size; c.align_x=al; c.extrude=.0004
        if font: c.font=D.fonts.load(font)
        c.materials.append(m); o=D.objects.new('t',c); o.location=loc; o.rotation_euler=rot; bpy.context.scene.collection.objects.link(o); return o
    red=plain('redink',(.35,.03,.02),.8); A=YAZI+'/anton-latin.ttf'
    txt('31',.135,(-.16,Yb-.017,1.74),(math.pi/2,0,0),A,blk); txt('DECEMBRE',.034,(-.16,Yb-.017,1.87),(math.pi/2,0,0),A,blk); txt('1909',.034,(-.16,Yb-.017,1.685),(math.pi/2,0,0),A,blk)
    W=bpy.context.scene.world.node_tree.nodes['Background']; W.inputs[0].default_value=(*lin('#5a3a18'),1); W.inputs[1].default_value=.12
    if emile: return emile_(txt)
def emile_(txt=None,loc=(.52,2.30,0)):
    r=char('DANNY_WHISPER',loc=loc,rz=0,phase=30)
    def col(n,c,rough=None):
        m=D.materials[n]
        for nd in m.node_tree.nodes:
            if nd.type=='BSDF_PRINCIPLED':
                for l in list(nd.inputs['Base Color'].links): m.node_tree.links.remove(l)
                nd.inputs['Base Color'].default_value=(*c,1)
    col('CH_WoolOliveDrab',(.022,.030,.055)); col('CH_PipingOlive',(.35,.05,.03))
    for o in D.objects:
        if 'Duffel' in o.name: o.hide_render=True
    # headphones
    bpy.context.view_layer.update(); h=D.objects['DANNY_WHISPER_Head']; dg=bpy.context.evaluated_depsgraph_get(); e=h.evaluated_get(dg); P=np.array([e.matrix_world@v.co for v in e.to_mesh().vertices]); return r,P
