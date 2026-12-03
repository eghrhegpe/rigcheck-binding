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
# apply -90Z so face -> -Y (glTF/Blender front convention)
for ob in bpy.data.objects:
    if ob.type=="MESH": ob.rotation_euler=(0,0,radians(-90))
bpy.context.view_layer.update()
for eng in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
    try: sc.render.engine=eng; break
    except TypeError: pass
sc.eevee.taa_render_samples=64
sc.view_settings.view_transform="Standard"
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.93,0.94,0.97,1)
w.node_tree.nodes["Background"].inputs[1].default_value=1.1
ld=bpy.data.lights.new("k","SUN"); ld.energy=2.2
lo=bpy.data.objects.new("k",ld); sc.collection.objects.link(lo); lo.rotation_euler=(radians(45),0,radians(40))
ld2=bpy.data.lights.new("f","SUN"); ld2.energy=0.9
lo2=bpy.data.objects.new("f",ld2); sc.collection.objects.link(lo2); lo2.rotation_euler=(radians(70),0,radians(-60))
dg=bpy.context.evaluated_depsgraph_get()
pts=[]
for ob in [o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]:
    eo=ob.evaluated_get(dg); me=eo.to_mesh()
    c=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",c); c=c.reshape(-1,3)
    mw=np.array(ob.matrix_world); pts.append(c@mw[:3,:3].T+mw[:3,3]); eo.to_mesh_clear()
P=np.vstack(pts); lo_,hi_=P.min(0),P.max(0)
ctr=Vector(((lo_+hi_)/2).tolist()); H=float(hi_[2]-lo_[2])
print("BBOX lo",np.round(lo_,4).tolist(),"hi",np.round(hi_,4).tolist(),"H",round(H,4))
cd=bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=900; sc.render.resolution_y=1200
def shot(name,d,osc,target=ctr,res=None):
    if res: sc.render.resolution_x,sc.render.resolution_y=res
    t=Vector(target); dv=Vector(d).normalized(); loc=t+dv*3.0
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(t-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"R_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
shot("front",(0,-1,0),H*1.06)
shot("side",(1,0,0),H*1.06)
shot("back",(0,1,0),H*1.06)
shot("threeq",(0.6,-0.8,0.1),H*1.06)
# head closeup
head=Vector((0.0,0.0,0.87))
shot("head",(0,-1,0),0.22,head,(900,900))
shot("head3q",(0.55,-0.83,0.1),0.22,head,(900,900))
shot("torso",(0,-1,0),0.40,Vector((0,0,0.60)),(900,900))
shot("legs",(0,-1,0),0.45,Vector((0,0,0.28)),(900,900))
print("REVIEW_DONE")
