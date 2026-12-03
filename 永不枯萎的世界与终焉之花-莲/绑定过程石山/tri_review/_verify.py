# -*- coding: utf-8 -*-
"""Verify the atlas GLB round-trips: import it, confirm 1 material / 1 image / UVs intact."""
import bpy, os
OUT = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(OUT,"lian_tri_atlas.glb"))
objs=[o for o in bpy.data.objects if o.type=="MESH"]
print("OBJECTS",len(objs))
print("MATS",[m.name for m in bpy.data.materials])
for im in bpy.data.images:
    print("IMAGE",im.name,im.size[:],im.source)
nuv=sum(1 for o in objs if o.data.uv_layers)
print("OBJS_WITH_UV",nuv,"of",len(objs))
tot=sum(len(o.data.polygons) for o in objs)
print("TOTAL_TRIS",tot)
# uv range
mn=1;mx=0
for o in objs:
    u=o.data.uv_layers.active
    for d in u.data:
        mn=min(mn,d.uv[0],d.uv[1]); mx=max(mx,d.uv[0],d.uv[1])
print("UV_RANGE",round(mn,5),round(mx,5))
print("DONE")
