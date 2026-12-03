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
for eng in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
    try: sc.render.engine=eng; break
    except TypeError: pass
sc.eevee.taa_render_samples=48
sc.view_settings.view_transform="Standard"
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1)
w.node_tree.nodes["Background"].inputs[1].default_value=1.2
ld=bpy.data.lights.new("s","SUN"); ld.energy=2.0
lo=bpy.data.objects.new("s",ld); sc.collection.objects.link(lo); lo.rotation_euler=(radians(40),0,radians(25))
cd=bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=1000; sc.render.resolution_y=1000
# eye region: face +X. eyes near x=+0.09, z=0.87
for name,tgt,osc in [
  ("eye_hi",  (0.088,0.045,0.872), 0.055),
  ("eye_hi2", (0.088,0.055,0.872), 0.030),
  ("hair_hi", (0.075,0.02,0.93), 0.12),
  ("hand_hi", (0.02,0.33,0.62), 0.09),
]:
    target=Vector(tgt); dv=Vector((1,0,0)).normalized(); loc=target+dv*3.0
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"hi_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
print("HI_DONE")
