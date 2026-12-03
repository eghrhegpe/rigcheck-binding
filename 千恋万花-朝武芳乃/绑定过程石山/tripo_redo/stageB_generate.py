"""stageA_sym → rigify_generate → 渲染 rest pose 目视验证

跳过权重复制（那要跑形变探针），只看骨架本身对称性。
"""
import bpy
import math
from mathutils import Vector

SRC = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\stageA_sym.blend"
OUT_BLEND = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\stageB_sym.blend"
OUT_PNG = r"D:\GameDev\assets-3d-model\_rigcheck\reports\anim_video\stageB_sym_restpose.png"

bpy.ops.wm.open_mainfile(filepath=SRC)

# 找 metarig
metarig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "Metarig" in o.name][0]
print("METARIG:", metarig.name, "bones:", len(metarig.data.bones))

# 生成 rig（不删 face 子树——芳乃有清晰五官，但先验证 rest pose，跳过 face 复杂性）
bpy.context.view_layer.objects.active = metarig
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.pose.rigify_generate()

# 找生成的 rig
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and o != metarig][0]
print("RIG:", rig.name, "bones:", len(rig.data.bones))

# 检查 DEF-* 骨架左右对称
def_elev = lambda bn: (
    math.degrees(math.asin(max(-1, min(1, (
        (rig.matrix_world @ rig.data.bones[bn].tail_local - rig.matrix_world @ rig.data.bones[bn].head_local).normalized().z
    )))))
    if bn in rig.data.bones else None
)
pairs = [("DEF-upper_arm.L", "DEF-upper_arm.R"), ("DEF-forearm.L", "DEF-forearm.R"),
         ("DEF-hand.L", "DEF-hand.R"), ("DEF-thigh.L", "DEF-thigh.R"), ("DEF-shin.L", "DEF-shin.R")]
print("=== DEF rest pose 对称校验 ===")
all_ok = True
for L, R in pairs:
    el, er = def_elev(L), def_elev(R)
    if el is not None and er is not None:
        diff = er - el
        ok = abs(diff) < 3
        all_ok = all_ok and ok
        print("  %-18s L=%+.1f R=%+.1f 差=%+.1f %s" % (L[4:-2], el, er, diff, "OK" if ok else "不对称"))
print("整体:", "PASS" if all_ok else "FAIL")

# 渲 rest pose 目视图
scn = bpy.context.scene
w = bpy.data.worlds.new("bg")
scn.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.85, 0.85, 1)
kd = bpy.data.lights.new("k", "SUN")
kd.energy = 4
k = bpy.data.objects.new("k", kd)
scn.collection.objects.link(k)
k.rotation_euler = (math.radians(60), 0, math.radians(-15))

pts = []
for o in [rig] + [o for o in bpy.data.objects if o.type == "MESH"]:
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

rig.show_in_front = True

scn.render.engine = "BLENDER_EEVEE"
scn.render.resolution_x = 768
scn.render.resolution_y = 768
scn.render.image_settings.file_format = "PNG"
scn.render.filepath = OUT_PNG
scn.frame_set(1)
bpy.ops.render.render(write_still=True)
print("PNG", OUT_PNG)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED", OUT_BLEND)
