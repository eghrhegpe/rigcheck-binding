import bpy, os
from mathutils import Vector
BLEND=r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\.work\tripo_redo\luhua_sym_animated.blend"
OUT=r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\.work\tripo_redo\rest_render"
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
rig=[o for o in bpy.data.objects if o.type=="ARMATURE" and "Luhua_Rig" in o.name][0]
# 清 NLA 停在 rest pose
rig.animation_data_clear()
scn=bpy.context.scene
meshes=[o for o in bpy.data.objects if o.type=="MESH" and o.parent==rig]
# 包围盒
pts=[]
for m in meshes:
    for c in m.bound_box: pts.append(m.matrix_world @ Vector(c))
lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
ctr=(lo+hi)/2; span=(hi-lo)
from math import radians
cam=bpy.data.objects.new("rc",bpy.data.cameras.new("rc")); scn.collection.objects.link(cam)
cam.data.type="ORTHO"; scn.camera=cam
d=span.length*3
cam.location=ctr+Vector((0,d,0))  # +Y front
cam.rotation_euler=(ctr-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.ortho_scale=max(span.x,span.z)*1.15
w=scn.world or bpy.data.worlds.new("w"); scn.world=w; w.use_nodes=True
bg=w.node_tree.nodes.get("Background")
if bg: bg.inputs[0].default_value=(0.85,0.85,0.85,1); bg.inputs[1].default_value=1
kd=bpy.data.lights.new("k","SUN"); kd.energy=4
k=bpy.data.objects.new("k",kd); scn.collection.objects.link(k); k.rotation_euler=(radians(60),0,radians(-15))
scn.render.engine="BLENDER_EEVEE"
scn.render.resolution_x=scn.render.resolution_y=768
scn.render.image_settings.file_format="PNG"
scn.render.filepath=os.path.join(OUT,"rest_front2.png")
bpy.ops.render.render(write_still=True)
print("REST_RENDER_DONE", os.path.join(OUT,"rest_front2.png"))
