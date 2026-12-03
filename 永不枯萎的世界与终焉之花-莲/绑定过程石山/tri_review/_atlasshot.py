# -*- coding: utf-8 -*-
"""Verify the atlas GLB: import it, check materials/UVs, render a 3-view (front/3q/side) like the tri route."""
import bpy, os, math, sys
import numpy as np
from mathutils import Vector

OUT = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB = os.path.join(OUT,"lian_tri_atlas.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.data.objects if o.type=="MESH"]
print("OBJECTS",len(objs))
mats=set()
for o in objs:
    for m in o.data.materials: mats.add(m.name)
print("MATERIALS",mats)
imgs=[i.name for i in bpy.data.images]
print("IMAGES",imgs)
nuv=sum(1 for o in objs if o.data.uv_layers)
print("OBJS_WITH_UV",nuv)
bb=[o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
print("BBOX",[round(x,4) for x in mn],[round(x,4) for x in mx])

# render: the asset faces +X, up +Y, arms +-Z
scn=bpy.context.scene
scn.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
scn.render.resolution_x=640; scn.render.resolution_y=900
scn.render.film_transparent=False
world=bpy.data.worlds.new("W"); scn.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.35,0.36,0.40,1)
world.node_tree.nodes["Background"].inputs[1].default_value=1.0
sun=bpy.data.objects.new("Sun",bpy.data.lights.new("Sun","SUN")); scn.collection.objects.link(sun)
sun.data.energy=3.0; sun.rotation_euler=(math.radians(70),0,math.radians(40))
cam_d=bpy.data.cameras.new("C"); cam=bpy.data.objects.new("C",cam_d); scn.collection.objects.link(cam)
scn.camera=cam
def look(loc, target):
    cam.location=Vector(loc)
    d=Vector(target)-Vector(loc)
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
center=Vector(((mn[0]+mx[0])/2,(mn[1]+mx[1])/2,(mn[2]+mx[2])/2))
dist=1.9
views={"front":(center.x+dist,center.y,center.z),
       "threeq":(center.x+dist*0.72,center.y+dist*0.7,center.z),
       "side":(center.x,center.y+dist,center.z)}
for name,loc in views.items():
    look(loc, center)
    scn.render.filepath=os.path.join(OUT,"A_"+name+".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED",name)
print("DONE")
