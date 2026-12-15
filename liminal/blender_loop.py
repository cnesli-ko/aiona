"""Blender içinde çalışır: parametrik mimari formlarla, başı ve sonu birleşen (kusursuz döngü) bir 3D animasyon render eder.
Kullanım: python liminal/blender_loop.py params.json   (pip install bpy)
params: form, seed, frames, width, height, samples, out (kare klasörü), bg, main, accent (0-1 RGB)."""
import bpy, json, math, random, sys
from mathutils import Euler

P = json.load(open(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else sys.argv[1]))
random.seed(P["seed"])
N = P["frames"]
TAU = 2 * math.pi

# ---------- sahne ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = P["width"], P["height"], 100
r.image_settings.file_format = "PNG"
r.filepath = P["out"].rstrip("/") + "/f_"
r.film_transparent = False
sc.cycles.device = "CPU"
sc.cycles.samples = P["samples"]
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
sc.cycles.max_bounces = 3
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 0
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
r.use_persistent_data = True
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
sc.view_settings.look = "None"

world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
bgn = world.node_tree.nodes["Background"]
bgn.inputs[0].default_value = (*P["bg"], 1); bgn.inputs[1].default_value = 0.35

def mat(name, rgb, rough=0.55, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        for k in ("Emission Color", "Emission"):
            if k in b.inputs:
                b.inputs[k].default_value = (*rgb, 1); break
        b.inputs["Emission Strength"].default_value = emit
    return m

M_MAIN = mat("main", P["main"], 0.6)
M_ACC = mat("acc", P["accent"], 0.35)
M_GLOW = mat("glow", P["accent"], 0.5, emit=3.0)
M_FLOOR = mat("floor", [c * 0.6 for c in P["bg"]], 0.8)

def box(sx, sy, sz, loc=(0, 0, 0), m=M_MAIN):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    bev = o.modifiers.new("b", "BEVEL"); bev.width = min(sx, sy, sz) * 0.08; bev.segments = 3
    o.data.materials.append(m)
    return o

def empty(loc=(0, 0, 0)):
    e = bpy.data.objects.new("e", None); e.location = loc; sc.collection.objects.link(e); return e

def key_rot(o, fn):          # fn(phase 0..1) -> (rx, ry, rz)
    for f in range(1, N + 2):
        o.rotation_euler = Euler(fn((f - 1) / N)); o.keyframe_insert("rotation_euler", frame=f)

def key_loc(o, fn):
    for f in range(1, N + 2):
        o.location = fn((f - 1) / N); o.keyframe_insert("location", frame=f)

def key_scale(o, fn):
    for f in range(1, N + 2):
        o.scale = fn((f - 1) / N); o.keyframe_insert("scale", frame=f)

def light(loc, energy, size, rot=(0, 0, 0), color=(1, 1, 1)):
    d = bpy.data.lights.new("L", "AREA"); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new("L", d); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o)

def camera(loc, target, lens=50):
    c = bpy.data.cameras.new("C"); c.lens = lens
    o = bpy.data.objects.new("C", c); o.location = loc; sc.collection.objects.link(o); sc.camera = o
    t = empty(target); tr = o.constraints.new("TRACK_TO"); tr.target = t
    tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return o

def floor(z=0):
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, z))
    bpy.context.active_object.data.materials.append(M_FLOOR)

# ---------- formlar (hepsi faz 0 ile 1'de aynı görüntüyü verir) ----------
def twist_tower():
    n = 26; h = 0.32; gap = 0.06
    lag = random.choice([0.03, 0.04, 0.05])
    for i in range(n):
        o = box(2.2, 2.2, h, (0, 0, i * (h + gap)), M_ACC if i % 6 == 3 else M_MAIN)
        key_rot(o, lambda p, i=i: (0, 0, math.radians(90) * (0.5 - 0.5 * math.cos(TAU * (p - i * lag)))))
    floor(-h / 2)
    camera((9.5, -9.5, 6.5), (0, 0, n * (h + gap) * 0.45), 42)
    light((4, -4, 14), 2500, 8, (0.3, 0, 0.8)); light((-8, 3, 3), 400, 6, (1.3, 0, -2.0), P["accent"])

def arch_tunnel():
    n = 14; sp = 2.4
    for i in range(n):
        g = empty((0, 0, 0))
        parts = [box(0.5, 0.5, 4.0, (-2.0, 0, 2.0)), box(0.5, 0.5, 4.0, (2.0, 0, 2.0)), box(4.5, 0.5, 0.5, (0, 0, 4.25))]
        for o in parts: o.parent = g
        if i % 3 == 0:
            for o in parts: o.data.materials[0] = M_ACC
        # kemerler kameraya doğru akar; kameranın arkasında başa döner, uzakta yavaşça belirir
        key_loc(g, lambda p, i=i: (0, ((i - p) % n) * sp - 12, 0))
        key_scale(g, lambda p, i=i: [min(1.0, max(0.001, (n - ((i - p) % n)) / 1.5))] * 3)
    floor(0)
    camera((0, -9, 2.0), (0, 10, 2.1), 30)
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, n * sp - 10, 3)); o = bpy.context.active_object
    o.rotation_euler = (math.radians(90), 0, 0); o.data.materials.append(M_GLOW)
    light((0, 4, 9), 1500, 6, (0, 0, 0))

def spiral_stair():
    n = 36; rise = 0.22; turn = TAU / 12
    g = empty()
    for i in range(n):
        a = i * turn
        o = box(2.2, 0.62, 0.10, (1.3 * math.cos(a), 1.3 * math.sin(a), i * rise), M_ACC if i % 12 == 0 else M_MAIN)
        o.rotation_euler = (0, 0, a); o.parent = g
    core = box(0.35, 0.35, n * rise + 1, (0, 0, (n * rise) / 2)); core.parent = g
    key_rot(g, lambda p: (0, 0, -turn * 3 * p))        # 3 basamak döner = simetrik, kusursuz
    key_loc(g, lambda p: (0, 0, -rise * 3 * p))         # ve 3 basamak aşağı iner: sonsuz merdiven
    camera((10.5, -10.5, 7.5), (0, 0, 3.0), 38)
    light((3, -3, 12), 2000, 6, (0.3, 0, 0.8)); light((-6, 4, 2), 300, 5, (1.4, 0, -2.3), P["accent"])

def column_wave():
    nx = ny = 11; s = 0.55
    kx, ky = random.choice([(1, 1), (1, 0), (2, 1), (1, 2)])
    for x in range(nx):
        for y in range(ny):
            o = box(s * 0.86, s * 0.86, 1.0, ((x - nx / 2) * s, (y - ny / 2) * s, 0),
                    M_ACC if (x + y) % 7 == 0 else M_MAIN)
            ph = (kx * x + ky * y) / (nx + ny) * 2
            key_scale(o, lambda p, ph=ph: (1, 1, 0.4 + 2.4 * (0.5 + 0.5 * math.sin(TAU * (p - ph)))))
    floor(-0.5)
    camera((7, -7, 6.2), (0, 0, 0.6), 45)
    light((2, -2, 10), 1800, 7, (0.2, 0, 0.7)); light((-6, 5, 3), 350, 5, (1.3, 0, -2.4), P["accent"])

def portal_frames():
    n = 9
    for i in range(n):
        s = 1 + i * 0.55; t = 0.18
        g = empty((0, 0, 0))
        for o in (box(s, t, t, (0, 0, s / 2)), box(s, t, t, (0, 0, -s / 2)), box(t, t, s, (s / 2, 0, 0)), box(t, t, s, (-s / 2, 0, 0))):
            o.parent = g
            if i % 3 == 1: o.data.materials[0] = M_ACC
        key_rot(g, lambda p, i=i: (0, math.radians(90) * (0.5 - 0.5 * math.cos(TAU * (p - i * 0.045))), 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3); bpy.context.active_object.data.materials.append(M_GLOW)
    camera((0, -14, 0.0), (0, 0, 0), 50)
    light((0, -6, 8), 1500, 8, (0.6, 0, 0)); light((5, 2, -4), 300, 5, (-2.2, 0.8, 0), P["accent"])

FORMS = dict(twist_tower=twist_tower, arch_tunnel=arch_tunnel, spiral_stair=spiral_stair,
             column_wave=column_wave, portal_frames=portal_frames)
FORMS[P["form"]]()

# yumuşak, eşit hızlı geçiş: anahtar kareleri doğrusal yap (fn zaten yumuşak)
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

bpy.ops.render.render(animation=True)
