
import bpy, sys
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"D:\GameDev\assets-3d-model\千恋万花-丛雨\绑定成品\congyu_textured.glb")
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
print("NOBJ",len(objs))
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
bpy.ops.object.join()
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
me=objs[0].data
me.calc_loop_triangles()
co=np.array([list(v.co) for v in me.vertices])
print("VT",co.shape,"TRI",len(me.loop_triangles))
print("DIM",(co.max(0)-co.min(0)).round(4).tolist())
print("MIN",co.min(0).round(4).tolist())
print("MAT",[m.name for m in me.materials])
print("VC",me.color_attributes.keys())
print("UV",me.uv_layers.keys())
from collections import Counter
ec=Counter()
for p in me.polygons:
    vs=list(p.vertices)
    for i in range(len(vs)):
        a,b=sorted((vs[i],vs[(i+1)%len(vs)]))
        ec[(a,b)]+=1
bad=[e for e,c in ec.items() if c!=2]
print("NONMANIFOLD",len(bad),"of",len(ec))
