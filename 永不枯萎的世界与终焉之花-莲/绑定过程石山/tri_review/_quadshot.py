# -*- coding: utf-8 -*-
"""Render the QUAD route's model with the same camera rig, for a three-way comparison."""
import bpy, os, math, sys
import numpy as np
from mathutils import Vector

OUT = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB = os.path.join(OUT,"quad_ref","quad.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
print("OBJS",len(objs),"MATS",len({m.name for o in objs for m in o.data.materials}))
print("IMAGES",[i.name for i in bpy.data.images][:8])
for o in objs:
    print("PART",o.name,"tris",len(o.data.polygons),"uv",bool(o.data.uv_layers))

scn=bpy.context.scene
try: scn.render.engine="BLENDER_EEVEE_NEXT"
except Exception: scn.render.engine="BLENDER_EEVEE"
scn.render.resolution_x=640; scn.render.resolution_y=900
w=bpy.data.worlds.new("W"); scn.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.30,0.32,0.38,1)
sun=bpy.data.objects.new("Sun",bpy.data.lights.new("Sun","SUN")); scn.collection.objects.link(sun)
sun.data.energy=3.5; sun.rotation_euler=(math.radians(75),0,math.radians(35))
cd=bpy.data.cameras.new("C"); cam=bpy.data.objects.new("C",cd); scn.collection.objects.link(cam)
scn.camera=cam
bb=[o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
print("BBOX",[round(x,4) for x in mn],[round(x,4) for x in mx])
ctr=Vector(((mn[0]+mx[0])/2,(mn[1]+mx[1])/2,(mn[2]+mx[2])/2))
d=1.9
for nm,loc in {"front":(ctr.x+d,ctr.y,ctr.z),"threeq":(ctr.x+d*0.7,ctr.y+d*0.72,ctr.z),"side":(ctr.x,ctr.y+d,ctr.z)}.items():
    cam.location=Vector(loc)
    cam.rotation_euler=(Vector(ctr)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=os.path.join(OUT,"C_quad_"+nm+".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED",nm)
print("DONE")
