"""FK 键变形验证 v2：to_mesh 数据先拷进 numpy，再改姿态"""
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
    me.free() if hasattr(me, "free") else None
    return arr.reshape(-1, 3).copy()

p0 = snap()
bpy.context.view_layer.objects.active = rig
for o in bpy.data.objects: o.select_set(o is rig)
bpy.ops.object.mode_set(mode="POSE")
b = rig.pose.bones["thigh_fk.R"]
b.rotation_quaternion = Euler((0.5236, 0, 0), "XYZ").to_quaternion()
bpy.context.view_layer.update()
p1 = snap()
d = np.linalg.norm(p1 - p0, axis=1)
print(f"  verts={len(p0)} moved_verts(>1mm)={(d*1000>1).sum()} max_disp={d.max()*1000:.1f} mm")
print("  DEFORM_OK" if d.max() > 0.001 else "  DEFORM_DEAD")
