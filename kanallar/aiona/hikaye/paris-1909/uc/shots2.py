from paris import *; import json
TL=json.load(open(pathlib.Path(__file__).with_name('cekimler.json'))); CUT=[round(q['start']*24) for q in TL]+[round(TL[-1]['end']*24)]
def mark2(loc,st,size):
    """series clue no.2: the same arch, now with a dot and a dash inside"""
    cu=D.curves.new('mark','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0032; cu.bevel_resolution=3
    def line(pts):
        s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
        for p,q in zip(s.points,pts): p.co=(q[0]*size,0,q[1]*size,1)
    line([(-.5,-.6)]+[(-.5*math.cos(math.pi*i/24),.5*math.sin(math.pi*i/24)) for i in range(25)]+[(.5,-.6)]); line([(-.72,-.6),(.72,-.6)])
    line([(-.2+.05*math.cos(6.2832*i/16),-.08+.05*math.sin(6.2832*i/16)) for i in range(17)]); line([(-.03,-.08),(.27,-.08)])
    m=plain('markbrass',lin('#E8A04A'),.3,1); b=m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(*lin('#FFB050'),1); b.inputs['Emission Strength'].default_value=st
    cu.materials.append(m); o=D.objects.new('mark',cu); o.location=loc; bpy.context.scene.collection.objects.link(o); return o
def desk():
    m=plain('desk',(.10,.045,.018),.42); n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; g=n.new('ShaderNodeNewGeometry'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(34,1.6,1); l.new(g.outputs['Position'],mp.inputs[0]); ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=1.6; ns.inputs['Detail'].default_value=9; ns.inputs['Distortion'].default_value=.7; l.new(mp.outputs[0],ns.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.33; e[1].position=.68; e[0].color=(.035,.014,.006,1); e[1].color=(.20,.090,.035,1); l.new(ns.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color']); bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.3; bp.inputs['Distance'].default_value=.002; l.new(ns.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal']); b.inputs['Coat Weight'].default_value=.12; return m
def freecam(k0,k1,F,lens):
    c=D.cameras.new('C'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=lens; o=D.objects.new('C',c); bpy.context.scene.collection.objects.link(o)
    for f,(p,r) in ((0,k0),(F,k1)): o.location=p; o.rotation_euler=r; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    bpy.context.scene.camera=o; return o
def build(s,w,h,spp):
    sc=reset(w,h,spp); i=int(s)-1; F=CUT[i+1]-CUT[i]; past=s in('5','6','7','9'); V=sc.view_settings
    if s=='1':
        esplanade(); V.exposure=1.0; camera(((0,-329.2,2.0),(0,0,118)),((0,-326.4,2.0),(0,0,121)),0,F,24)
        for y in(-300,-280,-260,-235,-210,-185,-160,-136):
            for sx in(-1,1):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=.26,location=(sx*9.5,y,4.28),segments=20,ring_count=12); o=bpy.context.object; o.data.materials.append(D.materials['lampbulb']); o.visible_diffuse=False; light('POINT',(sx*9.5,y,4),900,lin('#FFC27A'),.25)
                bpy.ops.mesh.primitive_cylinder_add(radius=.06,depth=4,location=(sx*9.5,y,2)); bpy.context.object.data.materials.append(D.materials['post'])
        char('AIONA_STAND',loc=(0,-318,0),phase=20); light('SPOT',(-2.2,-321.5,3.6),420,lin('#FFE6CF'),.4,(0,-318,1.0),spot=30)
    if s=='3':
        esplanade(); V.exposure=.9; char('AIONA_STAND',loc=(0,-121,0),phase=20); light('SPOT',(-2.2,-124.5,3.6),420,lin('#FFE6CF'),.4,(0,-121,1.0),spot=30); camera(((0,-127.6,1.45),(0,-60,17)),((0,-126.6,1.45),(0,-60,18.5)),0,F,24)
    if s=='6':
        esplanade(True,False); V.exposure=1.15; m=plain('aer',(.9,.45,.16),.3,1); 0
        for x,y in((-1,-1),(1,-1),(0,1.2)): bpy.ops.mesh.primitive_cylinder_add(radius=.035,depth=270,location=(x*.55,y*.55,137)); bpy.context.object.data.materials.append(m)
        for z,e in((40,150000),(80,120000),(135,90000),(200,60000)): light('POINT',(0,0,z),e,lin('#FFB765'),3)
        freecam(((0,-3.4,2),(math.pi+.03,0,-.10)),((0,-2.6,14),(math.pi+.015,0,.14)),F,20)
    if s in('5','7'):
        r,P=room(); V.exposure=1.35; light('SPOT',(-.55,.9,2.45),95,lin('#FFD2A0'),.12,(.52,2.4,1.35),spot=40); light('SPOT',(-.75,1.2,2.45),45,lin('#FFC98A'),.10,(-.95,2.7,1.65),spot=52); light('POINT',(-1.3,.2,1.7),7,lin('#FFB868'),.1); light('POINT',(1.3,.2,1.7),7,lin('#FFB868'),.1)
        if s=='5': camera(((0,-4.1,1.5),(0,2.7,1.60)),((0,-2.7,1.5),(0,2.7,1.58)),0,F,25)
        else: camera(((.02,-.55,1.55),(-.13,2.7,1.60)),((-.02,-.05,1.56),(-.17,2.7,1.61)),0,F,27)
    if s=='9':
        V.exposure=1.1; wood=desk(); pap=plain('sheet',(.66,.57,.41),.9); ink=plain('ink',(.03,.022,.03),.6); red=plain('redp',(.30,.03,.02),.5); br=plain('brass',(.62,.36,.11),.25,1); blk=plain('ebon',(.012,.011,.010),.35)
        n=pap.node_tree.nodes; l=pap.node_tree.links; ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=9; ns.inputs['Detail'].default_value=9; bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.004; l.new(ns.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],n['Principled BSDF'].inputs['Normal'])
        mesh('desk',[(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[(0,1,2,3)],[(-2,-2),(2,-2),(2,2),(-2,2)],wood)
        v=[];uv=[];f=[];N=30
        for j in range(N+1):
            for k in range(N+1): x,y=(k/N-.5)*.21,(j/N-.5)*.29; v.append((x,y,.0015+.010*max(0,(abs(x)/.105)**16*(.5+.5*math.sin(y*9)))+.012*max(0,y/.145-.55)**2)); uv.append((x,y))
        for j in range(N):
            for k in range(N): a=j*(N+1)+k; f.append((a,a+1,a+N+2,a+N+1))
        mesh('sheet',v,f,uv,pap)
        hw_=D.fonts.load(FONT); cv=D.fonts.load(str(pathlib.Path(__file__).with_name('Caveat%5Bwght%5D.ttf'))); an=D.fonts.load(YAZI+'/anton-latin.ttf')
        def txt(t,size,x,y,fnt,m,rz=0): c=D.curves.new('t','FONT'); c.body=t; c.size=size; c.align_x='CENTER'; c.font=fnt; c.extrude=.00015; c.materials.append(m); o=D.objects.new('t',c); o.location=(x,y,.0030); o.rotation_euler[2]=rz; sc.collection.objects.link(o)
        txt('STATION RADIOTÉLÉGRAPHIQUE',.0092,0,.112,an,ink); txt('TOUR EIFFEL',.0092,0,.099,an,ink); txt('31 décembre 1909, minuit',.0092,0,.076,hw_,ink,.02)
        def stroke(x0,x1,y,r): c=D.curves.new('s','CURVE'); c.dimensions='3D'; c.bevel_depth=r; s_=c.splines.new('POLY'); s_.points.add(3); [setattr(p,'co',(x0+(x1-x0)*q/3,y+.0004*math.sin(q*2+x0*400),.0026,1)) for q,p in enumerate(s_.points)]; c.materials.append(ink); c.use_fill_caps=True; sc.collection.objects.link(D.objects.new('s',c))
        for k,cd in enumerate(['.-','..','---','-.','.-']):
            xc=(k-2)*.0375; w_=sum(.0026 if e=='.' else .0092 for e in cd)+.0032*(len(cd)-1); x=xc-w_/2
            for e in cd: L=.0026 if e=='.' else .0092; stroke(x,x+L,.046,.0012); x+=L+.0032
            txt('AIONA'[k],.050,xc,-.004,cv,ink,.03*(k%2)-.01)
        c=D.curves.new('u','CURVE'); c.dimensions='3D'; c.bevel_depth=.0006
        for dy in(0,-.004): s_=c.splines.new('POLY'); s_.points.add(20); [setattr(p,'co',(-.085+.17*q/20,-.014+dy+.0012*math.sin(q*.7),.0026,1)) for q,p in enumerate(s_.points)]
        c.materials.append(red); sc.collection.objects.link(D.objects.new('u',c)); txt('?',.034,.0,-.066,hw_,red,.05)
        o=cyl(.0036,.15,(.075,-.075,.006),red,(math.pi/2,0,.5),6); o=cyl(.0037,.012,(.075+.081*math.sin(-.5)*-1,-.075-.081*math.cos(.5),.006),br,(math.pi/2,0,.5))
        # key of the telegraph, top left; round lamp pool
        bx(.09,.15,.018,(-.165,.10,.009),plain('kb',(.10,.045,.02),.35),.004); cyl(.004,.13,(-.165,.10,.034),br,(math.pi/2,0,0)); cyl(.016,.012,(-.165,.032,.042),blk); cyl(.007,.03,(-.165,.11,.03),br); cyl(.007,.03,(-.165,.15,.03),br)
        light('AREA',(-.28,.30,.62),5.5,lin('#FFC07A'),.10,(0,0,0)); light('AREA',(.5,-.4,.6),.8,lin('#FF9A4A'),.4,(0,0,0)); W=sc.world.node_tree.nodes['Background']; W.inputs[0].default_value=(*lin('#5a3a18'),1); W.inputs[1].default_value=.12
        freecam(((.0,-.10,.50),(.17,0,.05)),((.0,-.055,.41),(.12,0,.02)),F,34)
    if s=='10':
        esplanade(); V.exposure=.95; r=char('AIONA_STAND',loc=(0,-84,0),phase=40); light('SPOT',(-1.8,-87,3.2),260,lin('#FFE6CF'),.4,(0,-84,1.3),spot=30); camera(((0,-87.2,1.25),(0,-60,22)),((0,-86.5,1.22),(0,-60,25)),0,F,24)
    if s=='11':
        V.exposure=1.1; ir=plain('plate',(.11,.085,.065),.5,.45); n=ir.node_tree.nodes; l=ir.node_tree.links; g=n.new('ShaderNodeNewGeometry'); ns=n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=14; ns.inputs['Detail'].default_value=10; l.new(g.outputs['Position'],ns.inputs['Vector']); rp=n.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.35; rp.color_ramp.elements[1].position=.7; rp.color_ramp.elements[0].color=(.05,.045,.04,1); rp.color_ramp.elements[1].color=(.17,.115,.075,1); l.new(ns.outputs[0],rp.inputs[0]); l.new(rp.outputs[0],n['Principled BSDF'].inputs['Base Color']); bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.004; l.new(ns.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],n['Principled BSDF'].inputs['Normal'])
        sn=snowmat((.7,.76,.8)); bx(3,.04,4,(0,.02,1.5),ir,.002)
        for x in(-.27,.27): bx(.11,.035,4,(x,-.012,1.5),ir,.006)
        for z in(1.0,1.86): bx(3,.05,.15,(0,-.02,z),ir,.008); bx(3,.075,.022,(0,-.03,z+.086),sn,.010)
        def rivet(x,y,z): bpy.ops.mesh.primitive_uv_sphere_add(radius=.013,location=(x,y,z),segments=24,ring_count=12); o=bpy.context.object; o.scale[1]=.6; o.data.materials.append(ir); o.data.shade_smooth()
        for x in(-.30,-.24,.24,.30):
            for k in range(36): rivet(x,-.03,.3+k*.07)
        for z in(.96,1.04,1.82,1.90):
            for k in range(-20,21): rivet(k*.07,-.045,z)
        mark2((0,-.004,1.45),.55,.24)
        hd=char('AIONA_HAND',loc=(.10,-.17,1.175),rz=.35,phase=5); D.materials['CH_KeyBrass'].node_tree.nodes['GLOW'].outputs[0].default_value=.12
        light('POINT',(0,-.16,1.45),.9,lin('#FFA040'),.05); light('SPOT',(-.9,-1.3,2.2),26,lin('#D6E9F0'),.4,(0,0,1.4),spot=50); light('AREA',(-.2,-.5,2.6),7,lin('#D6E9F0'),.5,(0,0,1.7)); light('AREA',(1.2,-1.4,1.8),9,lin('#8FC4D2'),.6,(0,0,1.4)); W=sc.world.node_tree.nodes['Background']; W.inputs[0].default_value=(*lin('#16333d'),1); W.inputs[1].default_value=.5
        camera(((0,-1.2,1.42),(0,0,1.44)),((0,-1.0,1.42),(0,0,1.45)),0,F,40)
    far(sc.camera); cheap(); return dict(sc=sc,past=past,F=F)
