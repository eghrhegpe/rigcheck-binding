"""数值验证：小春 sym idle 是否真的驱动骨架（不是停在 rest pose）。
量 DEF-upper_arm.L 跨帧世界坐标位移。真动画应有 mm 级变化。
"""
import bpy
from mathutils import Vector

BLEND = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\koharu_sym_animated.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "Sym_Rig" in o.name][0]
print("RIG:", rig.name)

# idle action 帧范围
act = bpy.data.actions.get("idle")
print("idle range:", tuple(round(x, 1) for x in act.frame_range) if act else "NONE")

# 绑 action 到骨架（slot remap）
ad = rig.animation_data
want = "OB" + rig.name
if act:
    ad.action = act
    slots = list(getattr(act, "slots", []) or [])
    target = None
    for s in slots:
        if getattr(s, "identifier", "") == want:
            target = s
    if target is None and len(slots) == 1:
        target = slots[0]
    if target:
        ad.action_slot = target
        print("slot bound:", target.identifier)

scn = bpy.context.scene
bone = rig.pose.bones.get("DEF-upper_arm.L")
print("BONE:", bone.name if bone else "NONE")

positions = []
for f in [1, 30, 60, 90, 120]:
    scn.frame_set(f)
    mw = rig.matrix_world @ bone.matrix
    positions.append((f, mw.translation.copy()))

print("=== DEF-upper_arm.L head 世界坐标跨帧 ===")
base = positions[0][1]
maxdisp = 0.0
for f, p in positions:
    d = (p - base).length * 1000
    maxdisp = max(maxdisp, d)
    print("  frame=%3d (%.4f, %.4f, %.4f) 距frame1=%.2fmm" % (f, p.x, p.y, p.z, d))
print("最大位移:", round(maxdisp, 2), "mm")
print("判据: >1mm=真动画  <0.1mm=停在rest pose(没驱动)")
