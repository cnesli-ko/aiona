import bpy
def hexc(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def _new(n):
    m=bpy.data.materials.get('CH_'+n)
    if m: return m,None,None
    m=bpy.data.materials.new('CH_'+n)
    try: m.use_nodes=True
    except Exception: pass
    nt=m.node_tree; return m,nt,nt.nodes['Principled BSDF']
class _Pos:
    def __init__(s,N): a=N.new('ShaderNodeAttribute'); a.attribute_name='pos0'; s.outputs={'Object':a.outputs['Vector']}
def cloth(n,col,scale=420,bump=.25,sheen=.35,rough=.88,var=.12,twill=True,seam=True,wrinkle=.0):
    """woven cloth: twill/plain weave bump + fuzz noise + low freq colour variation; mesh attributes seam (groove) and wear"""
    m,nt,b=_new(n)
    if not nt: return m
    N=nt.nodes; L=nt.links; c=hexc(col)
    b.inputs['Roughness'].default_value=rough; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Sheen Roughness'].default_value=.45
    b.inputs['Sheen Tint'].default_value=tuple(min(1,x*1.2+.12) for x in c[:3])+(1,); b.inputs['Specular IOR Level'].default_value=.25
    tc=_Pos(N); 
    n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=9; n1.inputs['Detail'].default_value=4; L.new(tc.outputs['Object'],n1.inputs['Vector'])
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=scale; n2.inputs['Detail'].default_value=2; L.new(tc.outputs['Object'],n2.inputs['Vector'])
    w=N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value=scale*.55; w.inputs['Distortion'].default_value=1.2; w.bands_direction='DIAGONAL'; L.new(tc.outputs['Object'],w.inputs['Vector'])
    ad=N.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.5 if twill else .1; L.new(w.outputs['Fac'],ad.inputs[0]); L.new(n2.outputs['Fac'],ad.inputs[2])
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value=tuple(x*(1-var*1.6) for x in c[:3])+(1,); mx.inputs['B'].default_value=tuple(min(1,x*(1+var)) for x in c[:3])+(1,)
    mm=N.new('ShaderNodeMath'); mm.operation='MULTIPLY_ADD'; mm.inputs[1].default_value=.45; L.new(n2.outputs['Fac'],mm.inputs[0]); 
    m3=N.new('ShaderNodeMath'); m3.operation='MULTIPLY'; m3.inputs[1].default_value=.55; L.new(n1.outputs['Fac'],m3.inputs[0]); L.new(m3.outputs[0],mm.inputs[2]); 
    L.new(mm.outputs[0],mx.inputs['Factor'])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.0012; L.new(ad.outputs[0],bp.inputs['Height'])
    L.new(bp.outputs[0],b.inputs['Normal'])
    if wrinkle:
        nw=N.new('ShaderNodeTexNoise'); nw.inputs['Scale'].default_value=11; nw.inputs['Detail'].default_value=3; nw.inputs['Distortion'].default_value=1.4; L.new(tc.outputs['Object'],nw.inputs['Vector']); bw=N.new('ShaderNodeBump'); bw.inputs['Strength'].default_value=.6; bw.inputs['Distance'].default_value=wrinkle; L.new(nw.outputs['Fac'],bw.inputs['Height']); L.new(bw.outputs[0],bp.inputs['Normal'])
    if seam:
        at=N.new('ShaderNodeAttribute'); at.attribute_name='seamd'; sx=N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'],sx.inputs[0]); o=[]
        for k in 'XYZ': a=N.new('ShaderNodeMath'); a.operation='ABSOLUTE'; L.new(sx.outputs[k],a.inputs[0]); o.append(a.outputs[0])
        a=N.new('ShaderNodeMath'); a.operation='MINIMUM'; L.new(o[0],a.inputs[0]); L.new(o[1],a.inputs[1]); e=N.new('ShaderNodeMath'); e.operation='MINIMUM'; L.new(a.outputs[0],e.inputs[0]); L.new(o[2],e.inputs[1])
        r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs['From Min'].default_value=.0004; r.inputs['From Max'].default_value=.0045; r.inputs['To Min'].default_value=1; r.inputs['To Max'].default_value=0; L.new(e.outputs[0],r.inputs['Value'])
        r2=N.new('ShaderNodeMapRange'); r2.inputs['From Min'].default_value=.0002; r2.inputs['From Max'].default_value=.0016; r2.inputs['To Min'].default_value=.75; r2.inputs['To Max'].default_value=0; L.new(e.outputs[0],r2.inputs['Value'])
        dk=N.new('ShaderNodeMix'); dk.data_type='RGBA'; dk.blend_type='MULTIPLY'; dk.inputs['B'].default_value=(.25,.25,.25,1); L.new(mx.outputs['Result'],dk.inputs['A']); L.new(r2.outputs[0],dk.inputs['Factor'])
        L.new(dk.outputs['Result'],b.inputs['Base Color'])
        b2=N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.7; b2.inputs['Distance'].default_value=.003; b2.invert=True; L.new(r.outputs[0],b2.inputs['Height']); L.new(b2.outputs[0],bp.inputs['Normal'])
    else: L.new(mx.outputs['Result'],b.inputs['Base Color'])
    return m
def leather(n,col,rough=.42,bump=.15,scale=160):
    m,nt,b=_new(n)
    if not nt: return m
    N=nt.nodes; L=nt.links
    b.inputs['Base Color'].default_value=hexc(col); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.45
    tc=_Pos(N); v=N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=scale*2.2; L.new(tc.outputs['Object'],v.inputs['Vector'])
    n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=scale*.35; n1.inputs['Detail'].default_value=6; L.new(tc.outputs['Object'],n1.inputs['Vector'])
    a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.35; L.new(v.outputs['Distance'],a.inputs[0]); L.new(n1.outputs['Fac'],a.inputs[2])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.002; L.new(a.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    r=N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=rough-.1; r.inputs['To Max'].default_value=rough+.15; L.new(n1.outputs['Fac'],r.inputs['Value']); L.new(r.outputs[0],b.inputs['Roughness'])
    return m
def skin(n,col,blot=.15,rough=.55):
    m,nt,b=_new(n)
    if not nt: return m
    N=nt.nodes; L=nt.links; c=hexc(col)
    b.inputs['Roughness'].default_value=rough; b.inputs['Subsurface Weight'].default_value=.18; b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.008; b.inputs['Specular IOR Level'].default_value=.35
    tc=_Pos(N); n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=28; n1.inputs['Detail'].default_value=5; L.new(tc.outputs['Object'],n1.inputs['Vector'])
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value=c; mx.inputs['B'].default_value=(c[0]*(1-blot*.6),c[1]*(1-blot*1.8),c[2]*(1-blot*1.9),1); L.new(n1.outputs['Fac'],mx.inputs['Factor']); L.new(mx.outputs['Result'],b.inputs['Base Color'])
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=350; L.new(tc.outputs['Object'],n2.inputs['Vector'])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; bp.inputs['Distance'].default_value=.001; L.new(n2.outputs['Fac'],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    return m
def plain(n,col,rough=.5,metal=0,sheen=0):
    m,nt,b=_new(n)
    if not nt: return m
    b.inputs['Base Color'].default_value=hexc(col); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Sheen Weight'].default_value=sheen; return m
def brass(n='KeyBrass'):
    m,nt,b=_new(n)
    if not nt: return m
    N=nt.nodes; L=nt.links; b.inputs['Metallic'].default_value=1
    tc=_Pos(N); n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=90; n1.inputs['Detail'].default_value=7; L.new(tc.outputs['Object'],n1.inputs['Vector'])
    ao=N.new('ShaderNodeNewGeometry'); 
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value=hexc('#7A5524'); mx.inputs['B'].default_value=hexc('#E8B85A')
    r=N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.44; r.inputs['From Max'].default_value=.56; a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.25; L.new(n1.outputs['Fac'],a.inputs[0]); 
    p=N.new('ShaderNodeMath'); p.operation='MULTIPLY'; p.inputs[1].default_value=.76; L.new(ao.outputs['Pointiness'],p.inputs[0]); L.new(p.outputs[0],a.inputs[2]); L.new(a.outputs[0],r.inputs['Value']); L.new(r.outputs[0],mx.inputs['Factor']); L.new(mx.outputs['Result'],b.inputs['Base Color'])
    r2=N.new('ShaderNodeMapRange'); r2.inputs['To Min'].default_value=.5; r2.inputs['To Max'].default_value=.24; L.new(r.outputs[0],r2.inputs['Value']); L.new(r2.outputs[0],b.inputs['Roughness'])
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.1; bp.inputs['Distance'].default_value=.0006; L.new(n1.outputs['Fac'],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    g=N.new('ShaderNodeValue'); g.name=g.label='GLOW'; g.outputs[0].default_value=0; b.inputs['Emission Color'].default_value=hexc('#E8A04A'); L.new(g.outputs[0],b.inputs['Emission Strength'])
    return m
def hair(n,col,col2,rough=.38):
    """Principled (not hair bsdf) on strands: cheap, matte; root darker, strand variation by curve random"""
    m,nt,b=_new(n)
    if not nt: return m
    N=nt.nodes; L=nt.links; hi=N.new('ShaderNodeHairInfo')
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value=hexc(col); mx.inputs['B'].default_value=hexc(col2); L.new(hi.outputs['Random'],mx.inputs['Factor'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.45; b.inputs['Anisotropic'].default_value=.5
    L.new(mx.outputs['Result'],b.inputs['Base Color']); return m
