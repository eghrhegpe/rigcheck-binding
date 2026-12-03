"""目视验证 stageA_sym：把对称 metarig 和 tripo mesh 摆一起，正交渲 front 静帧。
只渲不判——肉眼确认 rest pose 左右对称、骨架落进肢体。
"""
import bpy
import math
import os
from mathutils import Vector

SRC = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\stageA_sym.blend"
OUT = r"D:\GameDev\assets-3d-model\_rigcheck\reports\anim_video\stageA_sym_front.png"

bpy.ops.wm.open_mainfile(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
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

# 取景：metarig + mesh 联合包围盒
pts = []
for o in [arm] + meshes:
    for c in o.bound_box:
        pts.append(o.matrix_world @ Vector(c))
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
center = (lo + hi) / 2
size = hi - lo

cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cd.ortho_scale = max(size.x, size.z) * 1.3
cam = bpy.data.objects.new("c", cd)
scn.collection.objects.link(cam)
loc = center + Vector((0, max(size) * 3, 0))
cam.location = loc
cam.rotation_euler = (center - loc).to_track_quat("-Z", "Y").to_euler()
scn.camera = cam

# 显示骨架（贴在 mesh 前）
arm.show_in_front = True

scn.render.engine = "BLENDER_EEVEE"
scn.render.resolution_x = 768
scn.render.resolution_y = 768
scn.render.image_settings.file_format = "PNG"
scn.render.filepath = OUT
scn.frame_set(1)
bpy.ops.render.render(write_still=True)
print("VIEW_SAVED", OUT)
