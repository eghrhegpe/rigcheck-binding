import bpy, os, sys, numpy as np
from mathutils import Vector
from math import radians

def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = argv()
glb, outdir = a[0], a[1]
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))

sc = bpy.context.scene
for ob in bpy.data.objects:
    ob.hide_render = ob.type != "MESH"

dg = bpy.context.evaluated_depsgraph_get()
pts = []
for ob in [o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]:
    eo = ob.evaluated_get(dg); me = eo.to_mesh()
    c = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", c); c=c.reshape(-1,3)
    mw = np.array(ob.matrix_world); w = c @ mw[:3,:3].T + mw[:3,3]
    pts.append(w); eo.to_mesh_clear()
big = [w for w in pts if len(w)>=100] or pts
P = np.vstack(big); lo,hi = P.min(0), P.max(0)
ctr = Vector(((lo+hi)/2).tolist()); spans = hi-lo

world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes=True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=0.6
sd = bpy.data.lights.new("sun","SUN"); sd.energy=0.6
sun = bpy.data.objects.new("sun", sd); sc.collection.objects.link(sun)
sun.rotation_euler=(radians(50),0,radians(30))
for eng in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng; break
    except TypeError: pass
sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=900; sc.render.resolution_y=900

H = float(spans[2]); SX = float(spans[0])
shots = [
  ("head_front", (0,0,H*0.42), H*0.17, (0,-1,0)),
  ("head_side",  (0,0,H*0.42), H*0.17, (1,0,0)),
  ("chest_front",(0,0,H*0.20), H*0.24, (0,-1,0)),
  ("hand_R",     (SX*0.47,0,H*0.35), H*0.09, (0,-1,0)),
  ("hand_R_top", (SX*0.47,0,H*0.35), H*0.09, (0,0,1)),
  ("skirt_front",(0,0,-H*0.16), H*0.24, (0,-1,0)),
  ("feet",       (0,0,-H*0.45), H*0.13, (0,-1,0)),
  ("hair_back",  (0,0,H*0.42), H*0.19, (0,1,0)),
]
dist = H*3
for name, off, osc, d in shots:
    target = ctr + Vector(off)
    dv = Vector(d); loc = target + dv*dist
    cd.ortho_scale = osc
    cam.location = loc
    cam.rotation_euler = (target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"cu_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", sc.render.filepath)
print("CU_DONE")
