import bpy, os, sys, numpy as np, json
from mathutils import Vector
from math import radians

def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a=argv(); glb,outdir=a[0],a[1]
os.makedirs(outdir,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
sc=bpy.context.scene
for ob in bpy.data.objects: ob.hide_render = ob.type!="MESH"
dg=bpy.context.evaluated_depsgraph_get()
pts=[]
for ob in [o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]:
    eo=ob.evaluated_get(dg); me=eo.to_mesh()
    c=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",c); c=c.reshape(-1,3)
    mw=np.array(ob.matrix_world); w=c@mw[:3,:3].T+mw[:3,3]; pts.append(w); eo.to_mesh_clear()
P=np.vstack([w for w in pts if len(w)>=100] or pts)
lo,hi=P.min(0),P.max(0); ctr=Vector(((lo+hi)/2).tolist())
world=bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
bg=world.node_tree.nodes.get("Background"); bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=0.6
sd=bpy.data.lights.new("sun","SUN"); sd.energy=0.6
sun=bpy.data.objects.new("sun",sd); sc.collection.objects.link(sun); sun.rotation_euler=(radians(50),0,radians(30))
for eng in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
    try: sc.render.engine=eng; break
    except TypeError: pass
sc.eevee.taa_render_samples=24; sc.view_settings.view_transform="Standard"
cd=bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=900; sc.render.resolution_y=900
D=3.0
# absolute world targets (character faces +X, up=+Z, head top z=1.0)
shots=[
  ("face",      (0.085, 0.0, 0.895), 0.145, (1,0,0)),
  ("eyes",      (0.105, 0.0, 0.918), 0.062, (1,0,0)),
  ("mouth",     (0.115, 0.0, 0.862), 0.050, (1,0,0)),
  ("face3q",    (0.085, 0.0, 0.890), 0.170, (0.75,-0.66,0)),
  ("handR",     (0.0, 0.42, 0.752), 0.075, (0,0,1)),
  ("handR_pal", (0.0, 0.42, 0.752), 0.075, (1,0,0)),
  ("armpit",    (0.06,-0.145,0.790), 0.110, (0.7,-0.7,0)),
  ("shoulder",  (0.03,-0.150,0.795), 0.130, (1,0,0)),
  ("necktie",   (0.10, 0.0, 0.815), 0.090, (1,0,0)),
  ("skirt",     (0.09, 0.0, 0.560), 0.230, (1,0,0)),
  ("knees",     (0.08, 0.0, 0.320), 0.180, (1,0,0)),
  ("shoe",      (0.08, 0.075, 0.030), 0.110, (1,0,0)),
  ("hairback",  (-0.09,0.0, 0.895), 0.180, (-1,0,0)),
  ("top",       (0.0, 0.0, 0.995), 0.240, (0,0,1)),
]
for name,tgt,osc,d in shots:
    target=Vector(tgt); dv=Vector(d).normalized(); loc=target+dv*D
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"v3_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
print("V3_DONE")
