"""打键前必查：1) 控制骨名/rotation_mode 2) IK/FK 开关当前值 3) 转一条 thigh_fk 后
evaluated mesh 是否真的动（FK 键能否变形）。只读，不落盘。"""
import bpy
from mathutils import Euler

bpy.ops.wm.open_mainfile(filepath="D:/GameDev/assets-3d-model/千恋万花-常陆茉子/绑定成品/matsuri_rigged_v5.blend")
rig = bpy.data.objects["Matsuri_Rig"]
body = bpy.data.objects["Matsuri_Body"]
pb = rig.pose.bones

want = ["chest","hips","head","torso","neck",
        "upper_arm_fk.L","forearm_fk.L","hand_fk.L",
        "upper_arm_fk.R","forearm_fk.R","hand_fk.R",
        "thigh_fk.L","shin_fk.L","foot_fk.L",
        "thigh_fk.R","shin_fk.R","foot_fk.R"]
print("=== [1] control bones ===")
for w in want:
    b = pb.get(w)
    print(f"  {w:16s} {'OK' if b else 'MISSING'}" + (f"  mode={b.rotation_mode}" if b else ""))

print("=== [2] IK/FK switches ===")
for b in pb:
    for k in list(b.keys()):
        if "ik_fk" in k.lower() or ("switch" in k.lower()):
            print(f"  {b.name:22s} {k} = {b[k]}")

print("=== [3] FK key -> deform check (thigh_fk.R) ===")
deps = bpy.context.evaluated_depsgraph_get()
me0 = body.evaluated_get(deps).to_mesh()
c0 = sum((v.co for v in me0.vertices), bpy.data.objects.new("t",None).location*0)  # centroid
c0 = [sum(v.co[i] for v in me0.vertices)/len(me0.vertices) for i in range(3)]
m0 = max((v.co - bpy.mathutils.Vector(c0)).length for v in me0.vertices) if hasattr(bpy,"mathutils") else None
import mathutils
cv0 = mathutils.Vector(c0)
spread0 = sorted(((v.co - cv0).length for v in me0.vertices), reverse=True)[:200]
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
for o in bpy.data.objects: o.select_set(o is rig)
bpy.ops.object.mode_set(mode="POSE")
b = pb["thigh_fk.R"]
b.rotation_mode = "QUATERNION"
b.rotation_quaternion = Euler((0.5236, 0, 0), "XYZ").to_quaternion()  # +30deg X
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
me1 = body.evaluated_get(deps).to_mesh()
c1 = [sum(v.co[i] for v in me1.vertices)/len(me1.vertices) for i in range(3)]
cv1 = mathutils.Vector(c1)
spread1 = sorted(((v.co - cv1).length for v in me1.vertices), reverse=True)[:200]
# 逐顶点最大位移（近似：按索引对齐）
md = max((v.co - me0.vertices[i].co).length for i, v in enumerate(me1.vertices))
print(f"  max vertex displacement after +30deg thigh_fk.R = {md*1000:.1f} mm")
print(f"  DEFORM_OK" if md > 0.001 else "  DEFORM_DEAD (IK 吞了 FK 键或骨无效)")
bpy.ops.object.mode_set(mode="OBJECT")
