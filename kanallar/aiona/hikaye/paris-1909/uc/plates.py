from shots2 import *
def build2(n,w=1080,h=1920,spp=20):
    sc=reset(w,h,spp); V=sc.view_settings; F=1
    if n=='far':     # whole tower, 1909
        esplanade(True); V.exposure=.55; c=camera(((0,-329.2,1.7),(0,0,112)),((0,-328.2,1.7),(0,0,113)),0,F,24)
        for y in(-306,-284,-260,-235,-210,-185,-160,-136):
            for sx in(-1,1):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=.26,location=(sx*9.5,y,4.28),segments=20,ring_count=12); o=bpy.context.object; o.data.materials.append(D.materials['lampbulb']); o.visible_diffuse=False; light('POINT',(sx*9.5,y,4),1100,lin('#FFC27A'),.25)
                bpy.ops.mesh.primitive_cylinder_add(radius=.06,depth=4,location=(sx*9.5,y,2)); bpy.context.object.data.materials.append(D.materials['post'])
    if n=='arch':    # under the arch, looking through it
        esplanade(True); V.exposure=.6; c=camera(((0,-100,1.35),(0,0,13.5)),((0,-99,1.35),(0,0,13.5)),0,F,27)
    if n=='room':
        room(False); V.exposure=1.3; c=camera(((1.72,-3.05,1.18),(-1.8,-3.05,1.18)),((1.70,-3.05,1.18),(-1.8,-3.05,1.18)),0,F,27); light('SPOT',(-.75,-3.0,2.35),75,lin('#FFC98A'),.12,(-1.8,-3.0,1.25),spot=95); light('POINT',(-1.35,-2.75,1.35),5,lin('#FFB868'),.08)
    far(sc.camera); cheap(); return sc
if __name__=='__main__':
    for n in sys.argv[1:]: sc=build2(n); sc.frame_set(0); sc.render.filepath=UC+f'/t/pl_{n}.png'; bpy.ops.render.render(write_still=True); print('OK',n)
