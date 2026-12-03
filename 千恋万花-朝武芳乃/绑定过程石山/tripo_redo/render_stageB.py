"""渲染 stageB_sym 的 rest pose 验证目视（对称骨架 + 贴图 mesh）"""
import bpy
import math
from mathutils import Vector

SRC = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\stageB_sym.blend"
OUT_PNG = r"D:\GameDev\assets-3d-model\_rigcheck\reports\anim_video\stageB_sym_restpose.png"

bpy.ops.wm.open_mainfile(filepath=SRC)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "Sym_Rig" in o.name][0]
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
scn = bpy.context.scene

# 亮白背景 + 主光
w = bpy.data.worlds.new("bg")
scn.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.85, 0.85, 1)
kd = bpy.data.lights.new("k", "SUN")
kd.energy = 4
k = bpy.data.objects.new("k", kd)
scn.collection.objects.link(k)
k.rotation_euler = (math.radians(60), 0, math.radians(-15))

# front 视角取景
pts = []
for o in [rig] + meshes:
    for c in o.bound_box:
        pts.append(o.matrix_world @ Vector(c))
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
center = (lo + hi) / 2
size = hi - lo

cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cd.ortho_scale = max(size.x, size.z) * 1.2
cam = bpy.data.objects.new("c", cd)
scn.collection.objects.link(cam)
loc = center + Vector((0, max(size) * 3, 0))
cam.location = loc
cam.rotation_euler = (center - loc).to_track_quat("-Z", "Y").to_euler()
scn.camera = cam

scn.render.engine = "BLENDER_EEVEE"
scn.render.resolution_x = 768
scn.render.resolution_y = 768
scn.render.image_settings.file_format = "PNG"
scn.render.filepath = OUT_PNG
scn.frame_set(1)
bpy.ops.render.render(write_still=True)
print("PNG", OUT_PNG)
