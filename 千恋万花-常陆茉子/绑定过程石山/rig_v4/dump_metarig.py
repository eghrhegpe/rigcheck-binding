import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils
addon_utils.enable("rigify", default_set=True, persistent=True)
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.active_object
bpy.ops.object.mode_set(mode="OBJECT")   # 必须退出编辑模式，data.bones 才写回真实坐标
print(f"[metarig] {arm.name} bones={len(arm.data.bones)}")
for b in arm.data.bones:
    h = arm.matrix_world @ b.head; t = arm.matrix_world @ b.tail
    print(f"B {b.name} h=({h.x:+.3f},{h.y:+.3f},{h.z:+.3f}) t=({t.x:+.3f},{t.y:+.3f},{t.z:+.3f})")
