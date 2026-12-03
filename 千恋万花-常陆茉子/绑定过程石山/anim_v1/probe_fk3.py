"""找对 IK_FK 值：分别试 0/1，看哪个让 FK 键生效"""
import bpy, numpy as np
from mathutils import Euler

bpy.ops.wm.open_mainfile(filepath="D:/GameDev/assets-3d-model/千恋万花-常陆茉子/绑定成品/matsuri_rigged_v5.blend")
rig = bpy.data.objects["Matsuri_Rig"]
body = bpy.data.objects["Matsuri_Body"]

def snap():
    deps = bpy.context.evaluated_depsgraph_get()
    me = body.evaluated_get(deps).to_mesh()
    arr = np.empty(len(me.vertices)*3, dtype=np.float64)
    me.vertices.foreach_get("co", arr)
    return arr.reshape(-1, 3).copy()

for val in (0.0, 1.0):
    for bn in ("thigh_parent.L", "upper_arm_parent.L"):
        rig.pose.bones[bn]["IK_FK"] = val
    bpy.context.view_layer.update()
    p0 = snap()
    for name, e in [("thigh_fk.L", (0.5236,0,0)), ("upper_arm_fk.L", (0.3491,0,0))]:
        rig.pose.bones[name].rotation_quaternion = Euler(e,"XYZ").to_quaternion()
    bpy.context.view_layer.update()
    p1 = snap()
    d = np.linalg.norm(p1-p0, axis=1)
    print(f"IK_FK={val}: max_disp={d.max()*1000:.1f}mm moved(>1mm)={(d*1000>1).sum()}")
    for name in ("thigh_fk.L","upper_arm_fk.L"):
        rig.pose.bones[name].rotation_quaternion = (1,0,0,0)
    bpy.context.view_layer.update()
