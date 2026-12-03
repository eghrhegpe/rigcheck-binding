import bpy, os, sys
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
w.node_tree.nodes["Background"].inputs[0].default_value=(0.95,0.95,0.97,1)
w.node_tree.nodes["Background"].inputs[1].default_value=1.0
ld=bpy.data.lights.new("k","SUN"); ld.energy=2.0
lo=bpy.data.objects.new("k",ld); sc.collection.objects.link(lo); lo.rotation_euler=(radians(40),0,radians(30))
cd=bpy.data.cameras.new("cam"); cd.type="ORTHO"
cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.resolution_x=1000; sc.render.resolution_y=1000
def shot(name,tgt,osc,d=(0,-1,0)):
    target=Vector(tgt); dv=Vector(d).normalized(); loc=target+dv*3.0
    cd.ortho_scale=osc; cam.location=loc
    cam.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=os.path.join(outdir,f"F_{name}.png")
    bpy.ops.render.render(write_still=True); print("SHOT",sc.render.filepath)
# glTF axes: X=face, Y=up, Z=arm. After -90Z: face->-Y, arm Z->X... let's shoot along -Y(front) and look at hand
# hand: part_12 z 0.175..0.403, y 0.733..0.767, x -0.045..0.028
shot("hand",(0.0,0.75,0.39),0.11,(0.25,-0.9,0.1))
shot("hand_top",(0.0,0.75,0.39),0.11,(0.1,0.15,1.0))
# shoulder hole: part_5 ctr (x0.010, up0.750, arm0.193)
shot("shoulderhole",(0.01,0.75,0.19),0.09,(0.4,-0.8,0.2))
print("F_DONE")
