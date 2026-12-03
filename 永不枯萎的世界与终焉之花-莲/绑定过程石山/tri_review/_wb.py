import bpy, os, sys, numpy as np
from mathutils import Vector
from math import radians
def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a=argv(); glb,outdir=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
sc=bpy.context.scene
for ob in bpy.data.objects: ob.hide_render = ob.type!="MESH"
sc.render.engine='BLENDER_WORKBENCH'
sc.display.shading.light='STUDIO'; sc.display.shading.color_type='SINGLE'
sc.display.shading.single_color=(0.6,0.6,0.6)
sc.display.shading.show_cavity=True
sc.display.shading.cavity_type='BOTH'
sc.display.shading.curvature_ridge_factor=1.0
sc.display.shading.curvature_valley_factor=1.0
sc.view_settings.view_transform='Standard'
cd=bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=900; sc.render.resolution_y=900
shots=[
  ("armpit_wb", (0.05,-0.135,0.785), 0.085, (0.7,-0.7,0)),
  ("armpit_wb2",(0.04,-0.130,0.760), 0.130, (0.6,-0.8,0)),
  ("shoulderhole",(0.02,-0.145,0.790), 0.150, (0,-1,0)),
  ("body_wb",   (0.05,0.0,0.60),   0.35,  (1,0,0)),
]
for name,tgt,osc,d in shots:
    target=Vector(tgt); dv=Vector(d).normalized(); loc=target+dv*3.0
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"wb_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
print("WB_DONE")
