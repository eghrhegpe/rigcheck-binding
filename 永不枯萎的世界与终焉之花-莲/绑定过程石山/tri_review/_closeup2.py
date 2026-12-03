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
lo,hi=P.min(0),P.max(0); ctr=Vector(((lo+hi)/2).tolist()); spans=hi-lo
world=bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
bg=world.node_tree.nodes.get("Background"); bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=0.6
sd=bpy.data.lights.new("sun","SUN"); sd.energy=0.6
sun=bpy.data.objects.new("sun",sd); sc.collection.objects.link(sun); sun.rotation_euler=(radians(50),0,radians(30))
for eng in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
    try: sc.render.engine=eng; break
    except TypeError: pass
sc.eevee.taa_render_samples=16; sc.view_settings.view_transform="Standard"
cd=bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=900; sc.render.resolution_y=900
H=float(spans[2]); SX=float(spans[1]); SZ=float(spans[0])
print("SPANS X,Y,Z =", spans.tolist(), "front is +X?")
# front = camera on +X side (face visible), side = +Y, back = -X
shots=[
  ("face_front", (SX*0.5,0,H*0.06), H*0.30, (1,0,0)),
  ("face3q",     (SX*0.42,-SX*0.42,H*0.06), H*0.30, (1,-1,0)),
  ("eyes",       (SX*0.42,0,H*0.10), H*0.115, (1,0,0)),
  ("shoulder_R", (SX*0.30,-SX*0.34,H*0.30), H*0.16, (1,-1,0)),
  ("hand_R",     (SX*0.48,-0.0,H*0.30), H*0.075, (1,0,0)),
  ("hand_R_top", (SX*0.48,-0.0,H*0.30), H*0.075, (0,0,1)),
  ("chest",      (SX*0.42,0,H*0.14), H*0.22, (1,0,0)),
  ("skirt",      (SX*0.40,0,-H*0.16), H*0.26, (1,0,0)),
  ("legs",       (SX*0.40,0,-H*0.34), H*0.24, (1,0,0)),
  ("feet",       (SX*0.40,0,-H*0.46), H*0.12, (1,0,0)),
  ("back_hair",  (-SX*0.5,0,H*0.10), H*0.30, (-1,0,0)),
  ("top_hair",   (0,0,H*0.50), H*0.26, (0,0,1)),
]
dist=H*3
for name,off,osc,d in shots:
    target=ctr+Vector(off); dv=Vector(d); loc=target+dv*dist
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"v2_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
print("V2_DONE")
