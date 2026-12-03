# 逐骨摆位导致 heat 全灭。为什么? T-pose metarig 的手臂骨沿 +X (head x=0.17 tail x=0.57 scaled...)
# 我们把 upper_arm.L 移到 ((0.097,0,0.749)->(0.1885,0,0.729)) —— 骨头方向略向下斜,长度 OK
# 嫌疑: 移动 upper_arm 后,它的子骨( forearm等 )被 eb.connect / parent 自动跟随? 没动它们时它们原位置
# 但 heat 失败通常因为骨骼 rolls/tails 无效。试试只摆 upper_arm.L 一根:
import bpy, math
import numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath="D:/GameDev/sandbox/20261128-fangnai-rig/fangnai_v1_fixed.obj")
mesh = bpy.context.object
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
mesh.rotation_euler[2]=math.radians(90)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.preferences.addon_enable(module='rigify')
bpy.ops.object.armature_human_metarig_add()
arm=bpy.context.object
arm.scale=(0.5,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones
b=eb['upper_arm.L']
print("before head:", [round(c,3) for c in b.head], "tail:", [round(c,3) for c in b.tail])
# 只动 head 附近 —— 用标准 T-pose 缩放位置, 不改
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO', keep_transform=True)
zero=sum(1 for v in mesh.data.vertices if not any(g.weight>0.001 for g in v.groups))
print("DEFAULT-T zero:", zero, "of", len(mesh.data.vertices))
# stage2 续: generate + rename
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name="Fangnai_Rig_V1"
bpy.ops.object.mode_set(mode='OBJECT')
bone_map={}
for b in rig.data.bones:
    if b.use_deform and b.name.startswith("DEF-"):
        bone_map.setdefault(b.name[4:], b.name)
for vg in list(mesh.vertex_groups.keys()):
    if vg in bone_map:
        mesh.vertex_groups[vg].name = bone_map[vg]
mesh.parent=rig
for m in mesh.modifiers:
    if m.type=='ARMATURE': m.object=rig
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
print("V1CTEST zero:", counts.count(0), "over4:", sum(1 for c in counts if c>4), "max:", max(counts))
