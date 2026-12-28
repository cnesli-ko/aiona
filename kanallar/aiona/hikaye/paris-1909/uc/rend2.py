import sys; from shots2 import *; import time,os,math
DR=os.environ.get('DRAFT'); W,H,SP=(648,1152,10) if DR else (1080,1920,20); O=UC+'/k/'; os.makedirs(O,exist_ok=True)
STEP={'1':12,'3':12,'5':40,'6':6,'7':44,'9':31,'10':10,'11':28}
def keys(s,F):
    st=STEP[s]; k=list(range(0,F,st))
    if F-k[-1]<st*.4: k.pop()
    return k+[F]
for s in sys.argv[1:]:
    b=build(s,W,H,SP); sc=b['sc']; cam=sc.camera; vl=sc.view_layers[0]; dof=cam.data.dof.use_dof; meta={}
    for f in range(0,b['F']+1):
        sc.frame_set(f); m=cam.matrix_world; meta[f]=[list(r) for r in m]
    json.dump(dict(F=b['F'],past=b['past'],lens=cam.data.lens,sh=cam.data.sensor_height,keys=keys(s,b['F']),cam=meta),open(O+f's{s}.json','w'))
    for f in keys(s,b['F']):
        p=O+f's{s}_{f:04d}'
        if os.path.exists(p+'.exr') and os.path.exists(p+'.png'): continue
        t=time.time(); sc.frame_set(f); sc.cycles.samples=SP; sc.cycles.use_denoising=True; cam.data.dof.use_dof=dof; vl.use_pass_position=False
        sc.render.image_settings.media_type='IMAGE'; sc.render.image_settings.file_format='PNG'; sc.render.filepath=p+'.png'; bpy.ops.render.render(write_still=True); t1=time.time()
        if True:
            sc.cycles.samples=1; sc.cycles.use_denoising=False; cam.data.dof.use_dof=False; vl.use_pass_position=True
            sc.render.image_settings.media_type='MULTI_LAYER_IMAGE'; sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER'; sc.render.image_settings.color_depth='32'; sc.render.filepath=p+'.exr'; bpy.ops.render.render(write_still=True)
        else: open(p+'.exr','w').close()
        print('DONE',s,f,round(t1-t),round(time.time()-t1),flush=True)
