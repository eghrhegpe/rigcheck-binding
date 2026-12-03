import bpy, os, sys, numpy as np
from mathutils import Vector, Euler
from math import radians

def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a=argv(); glb,outdir=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
sc=bpy.context.scene
for ob in bpy.data.objects: ob.hide_render = ob.type!="MESH"
# apply the proposed fix: rotate -90 deg about Z so face points -Y (Blender/glTF front)
for ob in bpy.data.objects:
    if ob.type=="MESH":
        ob.rotation_euler = Euler((0,0,radians(-90)))
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
pts=[]
for ob in [o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]:
    eo=ob.evaluated_get(dg); me=eo.to_mesh()
    c=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",c); c=c.reshape(-1,3)
    mw=np.array(ob.matrix_world); w=c@mw[:3,:3].T+mw[:3,3]; pts.append(w); eo.to_mesh_clear()
P=np.vstack([w for w in pts if len(w)>=100] or pts)
lo,hi=P.min(0),P.max(0)
print("AFTER_ROT_Z-90  min=",np.round(lo,4).tolist()," max=",np.round(hi,4).tolist()," span=",np.round(hi-lo,4).tolist())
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
sc.render.resolution_x=1000; sc.render.resolution_y=1000
ctr=Vector(((lo+hi)/2).tolist()); H=float(hi[2]-lo[2])
for name,d,osc in [("rot_front",(0,-1,0),H*1.15),("rot_side",(1,0,0),H*1.15),("rot_3q",(0.7,-0.7,0.15),H*1.15)]:
    target=ctr; dv=Vector(d).normalized(); loc=target+dv*3.0
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"fix_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
print("ROT_DONE")
