"""Blender içinde çalışır: gerçekçi malzeme ve ışıkla, başı ve sonu birleşen (kusursuz döngü) mimari bir 3D animasyon render eder.
Kullanım: python liminal/blender_loop.py params.json   (pip install bpy)
params: form, seed, frames, width, height, samples, out (kare klasörü), bg, main, accent (0-1 RGB)."""
import bpy, json, math, random, sys
from mathutils import Euler, Vector

P = json.load(open(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else sys.argv[1]))
random.seed(P["seed"])
N = P["frames"]
TAU = 2 * math.pi
BG, MAIN, ACC = P["bg"], P["main"], P["accent"]

# ---------------------------------------------------------------- sahne
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = P["width"], P["height"], 100
r.image_settings.file_format = "PNG"
r.filepath = P["out"].rstrip("/") + "/f_"
r.use_persistent_data = True
cy = sc.cycles
cy.device = "CPU"
cy.samples = P["samples"]
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
cy.use_denoising = True
try: cy.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
cy.max_bounces = 4; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 4
cy.caustics_reflective = cy.caustics_refractive = False
vs = sc.view_settings
vs.view_transform = "AgX"
for look in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
    try: vs.look = look; break
    except Exception: pass
vs.exposure = P.get("exposure", 0.6)

world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bgn = wn["Background"]
grad = wn.new("ShaderNodeTexGradient"); grad.gradient_type = "LINEAR"
tc = wn.new("ShaderNodeTexCoord"); mp = wn.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value = (0, math.radians(-90), 0)          # dikey gökyüzü gradyanı
ramp = wn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (*[c * 1.6 for c in BG], 1)
ramp.color_ramp.elements[1].color = (*[min(1, c * 0.35 + a * 0.25) for c, a in zip(BG, ACC)], 1)
wl.new(tc.outputs["Generated"], mp.inputs["Vector"]); wl.new(mp.outputs["Vector"], grad.inputs["Vector"])
wl.new(grad.outputs["Fac"], ramp.inputs["Fac"]); wl.new(ramp.outputs["Color"], bgn.inputs["Color"])
bgn.inputs["Strength"].default_value = 1.0

# ---------------------------------------------------------------- malzemeler
def _principled(m):
    return m.node_tree.nodes["Principled BSDF"]

def _set(b, names, v):
    for n in names:
        if n in b.inputs:
            b.inputs[n].default_value = v; return

def mat_stone(name, rgb, scale=6.0, rough=0.75, bump=0.25, veins=False):
    """Beton / traverten: renk dalgalanması + ince yüzey dokusu."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = _principled(m)
    tex = n.new("ShaderNodeTexWave" if veins else "ShaderNodeTexNoise")
    if veins:
        tex.inputs["Scale"].default_value = scale * 0.6; tex.inputs["Distortion"].default_value = 6
        tex.inputs["Detail"].default_value = 3
    else:
        tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = 8
    cr = n.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*[c * 0.72 for c in rgb], 1)
    cr.color_ramp.elements[1].color = (*[min(1, c * 1.12) for c in rgb], 1)
    l.new(tex.outputs["Fac"], cr.inputs["Fac"]); l.new(cr.outputs["Color"], b.inputs["Base Color"])
    fine = n.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = scale * 14; fine.inputs["Detail"].default_value = 6
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.02
    l.new(fine.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    return m

def mat_metal(name, rgb, rough=0.28):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = _principled(m)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = rough
    return m

def mat_polished(name, rgb, rough=0.08):
    m = mat_stone(name, rgb, scale=3, rough=rough, bump=0.03, veins=True)
    _set(_principled(m), ["Coat Weight", "Clearcoat"], 0.4)
    return m

def mat_glass(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = _principled(m)
    b.inputs["Base Color"].default_value = (*[0.6 + c * 0.4 for c in rgb], 1); b.inputs["Roughness"].default_value = 0.04
    _set(b, ["Transmission Weight", "Transmission"], 1.0); b.inputs["IOR"].default_value = 1.45
    return m

def mat_glow(name, rgb, strength=6.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = _principled(m)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    _set(b, ["Emission Color", "Emission"], (*rgb, 1)); b.inputs["Emission Strength"].default_value = strength
    return m

STONE = mat_stone("stone", MAIN)
STONE_V = mat_stone("travertine", MAIN, scale=4, rough=0.6, veins=True)
DARK = mat_stone("dark", [c * 0.45 for c in MAIN], rough=0.85)
METAL = mat_metal("brass", ACC)
FLOOR = mat_polished("floor", [max(0.02, c * 0.5) for c in MAIN])
GLASS = mat_glass("glass", BG)
GLOW = mat_glow("glow", [min(1, a * 1.1) for a in ACC])

# ---------------------------------------------------------------- yardımcılar
def _apply_scale(o):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(scale=True); o.select_set(False)

def bevel(o, w=0.02, seg=3):
    m = o.modifiers.new("bev", "BEVEL"); m.width = w; m.segments = seg; m.limit_method = "ANGLE"
    return o

def box(sx, sy, sz, loc=(0, 0, 0), m=None, bw=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.scale = (sx, sy, sz); _apply_scale(o)
    o.data.materials.append(m or STONE)
    return bevel(o, min(bw, min(sx, sy, sz) * 0.3))

def cyl(r, h, loc=(0, 0, 0), m=None, verts=48, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=verts, rotation=rot)
    o = bpy.context.active_object; o.data.materials.append(m or STONE)
    bpy.ops.object.shade_smooth()
    return o

def cut(target, cutter):
    m = target.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = cutter
    cutter.hide_render = True; cutter.display_type = "WIRE"
    # bevel'i boolean'dan sonra uygula
    for mod in list(target.modifiers):
        if mod.type == "BEVEL":
            target.modifiers.move(list(target.modifiers).index(mod), len(target.modifiers) - 1)

def empty(loc=(0, 0, 0)):
    e = bpy.data.objects.new("e", None); e.location = loc; sc.collection.objects.link(e); return e

def keys(o, path, fn):       # fn(faz 0..1) -> değer; faz 1 = faz 0 (kusursuz döngü)
    for f in range(1, N + 2):
        v = fn((f - 1) / N)
        if path == "rotation_euler": v = Euler(v)
        setattr(o, path, v); o.keyframe_insert(path, frame=f)

def sun(rot, strength=4.0, angle=1.2, color=None):
    d = bpy.data.lights.new("S", "SUN"); d.energy = strength; d.angle = math.radians(angle)
    d.color = color or [min(1, 0.85 + a * 0.15) for a in ACC]
    o = bpy.data.objects.new("S", d); o.rotation_euler = Euler([math.radians(a) for a in rot]); sc.collection.objects.link(o)

def area(loc, energy, size, rot=(0, 0, 0), color=(1, 1, 1)):
    d = bpy.data.lights.new("A", "AREA"); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new("A", d); o.location = loc; o.rotation_euler = Euler([math.radians(a) for a in rot])
    o.visible_camera = False; o.visible_glossy = False          # ışık panelinin kendisi görünmesin
    sc.collection.objects.link(o)

def camera(loc, target, lens=35, fstop=None, focus=None):
    c = bpy.data.cameras.new("C"); c.lens = lens; c.clip_end = 500
    o = bpy.data.objects.new("C", c); o.location = loc; sc.collection.objects.link(o); sc.camera = o
    t = empty(target); tr = o.constraints.new("TRACK_TO"); tr.target = t
    tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    if fstop:
        c.dof.use_dof = True; c.dof.aperture_fstop = fstop
        c.dof.focus_distance = focus or (Vector(loc) - Vector(target)).length
    return o, t

# ---------------------------------------------------------------- formlar
def endless_arcade():
    """Traverten kemerli sonsuz revak; yandan giren güneş kemerlerin gölgesini zemine düşürür."""
    n = 16; sp = 3.2; h = 5.2; w = 4.2; t = 0.7
    for i in range(n):
        g = empty()
        for side in (-1, 1):                       # iki yan duvar, her birinde kemerli açıklık
            wall = box(t, sp, h + 1.2, (side * (w / 2 + t / 2), 0, (h + 1.2) / 2), STONE_V)
            hole = box(t * 3, sp * 0.62, h * 0.62, (side * (w / 2 + t / 2), 0, h * 0.31))
            arc = cyl(sp * 0.31, t * 3, (side * (w / 2 + t / 2), 0, h * 0.62), rot=(0, math.radians(90), 0))
            cut(wall, hole); cut(wall, arc)
            wall.parent = g; hole.parent = g; arc.parent = g
            cap = box(t * 1.25, sp * 0.98, 0.18, (side * (w / 2 + t / 2), 0, h + 1.25), DARK); cap.parent = g
        beam = box(w + 2 * t, 0.35, 0.45, (0, 0, h + 1.0), STONE); beam.parent = g
        keys(g, "location", lambda p, i=i: (0, ((i - p) % n) * sp - 2 * sp, 0))
    bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.active_object.data.materials.append(FLOOR)
    box(w, 0.3, h + 1.2, (0, (n - 2.4) * sp, (h + 1.2) / 2), GLOW)       # uzak uçta ışık kapısı
    camera((0.0, -sp * 1.2, 1.7), (0, 20, 2.6), 20, fstop=4.0, focus=9)
    sun((58, 0, -62), 7.0, 0.6)

def oculus_dome():
    """Kasetli kubbe (Pantheon gibi), ortada oculus: içeriden yukarı bakış, oculus'tan giren güneş."""
    import bmesh
    R = 8.0; k = 40
    g = empty()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=k, v_segments=24, radius=R)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01 or v.co.z > R * 0.97], context="VERTS")
    sel = [f for f in bm.faces if 0.10 * R < f.calc_center_median().z < 0.94 * R]
    res = bmesh.ops.inset_individual(bm, faces=sel, thickness=0.16, depth=0.0)
    for f in sel:                                       # kaset tabanını dışa it (içeriden bakınca gömülü)
        nrm = f.calc_center_median().normalized()
        for v in f.verts: v.co += nrm * 0.45
        f.material_index = 1
    me = bpy.data.meshes.new("dome"); bm.to_mesh(me); bm.free()
    dome = bpy.data.objects.new("dome", me); sc.collection.objects.link(dome)
    me.materials.append(STONE); me.materials.append(DARK)
    sol = dome.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.6; sol.offset = 1
    bevel(dome, 0.03, 2)
    dome.parent = g
    zr = R * 0.97; rr = math.sqrt(R * R - zr * zr)
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.12, location=(0, 0, zr), major_segments=96)
    t = bpy.context.active_object; t.data.materials.append(METAL); bpy.ops.object.shade_smooth(); t.parent = g
    keys(g, "rotation_euler", lambda p: (0, 0, TAU / k * p))       # bir kaset kadar döner = kusursuz
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.active_object.data.materials.append(FLOOR)
    camera((0, -4.5, 1.2), (0, 1.5, 7.0), 15, fstop=8, focus=8)
    sun((55, 0, 180), 16.0, 0.5)
    area((0, 0, 0.3), 500, 8, (0, 0, 0), [min(1, 0.6 + a * 0.4) for a in ACC])   # zeminden yansıyan sıcak dolgu

def kinetic_facade():
    """Pirinç dikey lameller dalga gibi döner; gölgeleri beton duvarda akar."""
    n = 28; gap = 0.42
    box(n * gap + 2, 0.4, 8, (0, 1.6, 3.6), STONE)
    for i in range(n):
        x = (i - n / 2) * gap
        fin = box(0.05, 0.36, 7.0, (x, 0, 3.6), METAL, bw=0.01)
        keys(fin, "rotation_euler", lambda p, i=i: (0, 0, math.radians(80) * (0.5 - 0.5 * math.cos(TAU * (p - i / n * 1.5)))))
    box(n * gap + 2, 2.2, 0.35, (0, 0.6, 7.3), DARK); box(n * gap + 2, 2.2, 0.3, (0, 0.6, -0.05), DARK)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.2)); bpy.context.active_object.data.materials.append(FLOOR)
    camera((-5.5, -13.0, 2.4), (0.8, 0.8, 3.4), 34, fstop=4.0, focus=13.5)
    sun((55, 0, -35), 6.0, 0.6)

def infinite_stair():
    """Yukarıdan bakılan helezon merdiven boşluğu: sonsuza kadar aşağı iner."""
    steps_per_turn = 20; turns = 7; rise = 0.19; R = 2.6
    n = steps_per_turn * turns; turn = TAU / steps_per_turn
    g = empty()
    for i in range(n):
        a = i * turn; z = -i * rise
        s = box(1.7, 0.55, 0.16, ((R - 0.85) * math.cos(a), (R - 0.85) * math.sin(a), z),
                STONE if i % steps_per_turn else DARK, bw=0.015)
        s.rotation_euler = (0, 0, a); s.parent = g
        if i % 2 == 0:                                 # korkuluk dikmeleri
            pst = cyl(0.018, 0.95, ((R - 1.75) * math.cos(a), (R - 1.75) * math.sin(a), z + 0.55), METAL, 8)
            pst.parent = g
    shaft = cyl(R + 0.4, n * rise + 6, (0, 0, -n * rise / 2), DARK, 96)
    inner = cyl(R, n * rise + 8, (0, 0, -n * rise / 2), verts=96); cut(shaft, inner)
    shaft.parent = g; inner.parent = g
    step_n = 2
    keys(g, "rotation_euler", lambda p: (0, 0, -turn * step_n * p))
    keys(g, "location", lambda p: (0, 0, rise * step_n * p))
    light = cyl(0.35, 0.2, (0, 0, -n * rise - 1), GLOW); light.parent = g
    camera((0.0, -0.25, 1.6), (0, 0, -10), 16, fstop=8, focus=6)
    area((0, 0, 2.6), 120, 3, (0, 0, 0))
    sun((8, 0, 0), 1.2, 3.0)

def twist_tower():
    """Döner döşeme plakaları ve cam bantlı kule; suda yansır, gün batımı ışığı."""
    n = 30; h = 0.22; fh = 0.58; lag = random.choice([0.025, 0.035])
    for i in range(n):
        g = empty()
        slab = box(2.6, 2.6, h, (0, 0, i * fh), STONE, bw=0.04); slab.parent = g
        glass = box(2.3, 2.3, fh - h, (0, 0, i * fh + fh / 2), GLASS, bw=0.005); glass.parent = g
        if i % 5 == 0:
            band = box(2.66, 2.66, 0.05, (0, 0, i * fh + h / 2 + 0.01), METAL, bw=0.01); band.parent = g
        keys(g, "rotation_euler", lambda p, i=i: (0, 0, math.radians(90) * (0.5 - 0.5 * math.cos(TAU * (p - i * lag)))))
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.12)); bpy.context.active_object.data.materials.append(
        mat_polished("water", [c * 0.25 for c in BG], 0.06))
    camera((17, -17, 6.0), (0, 0, n * fh * 0.47), 36, fstop=8)
    sun((76, 0, 40), 6.0, 1.0)
    area((-10, 6, 4), 1200, 10, (70, 0, -120), [min(1, a) for a in ACC])

FORMS = dict(endless_arcade=endless_arcade, oculus_dome=oculus_dome, kinetic_facade=kinetic_facade,
             infinite_stair=infinite_stair, twist_tower=twist_tower)
FORMS[P["form"]]()

# eşit hızlı geçiş: anahtar kareler doğrusal (fonksiyonlar zaten yumuşak)
def _fcurves(a):
    if hasattr(a, "layers") and a.layers:          # Blender 4.4+ katmanlı aksiyonlar
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    yield from cb.fcurves
    elif hasattr(a, "fcurves"):
        yield from a.fcurves

for a in bpy.data.actions:
    for fc in _fcurves(a):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"

if P.get("still"):                                   # önizleme: sadece istenen kareler
    for f in P["still"]:
        sc.frame_set(f); r.filepath = P["out"].rstrip("/") + f"/s_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
