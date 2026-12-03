"""千恋万花-丛雨 预处理+landmark 测量: 导入 OBJ → 焊 0.1mm → 重算法线 → 非流形/连通块读数 → 关节 landmark 提取.

底模 = obj原始模型/丛雨-和服4.obj（4 版体检最优：焊后 39 块 / nm 84 / 绕向冲突 13 / 边界边 1502，渲染确认完整单人 T-pose）。
模型姿态: T-pose, 手臂沿 ±X, 脚在 z_min（待 v4w 渲染实证脸朝向）。
与鞍马小春模板（.work/prep_koharu.py 路线）的差异：本件是 quad-remesh 脏件，焊接**非空操作**，
焊后仍有 ~790 个 <100 点碎片块——先如实记录，删不删在绑骨前按 seam/权重表现决定。
输出: prep_report.json（喂给 rig_congyu.py 的摆位数字）+ congyu_welded.blend
"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = argv[0]
ROOT = argv[1]  # .work 目录, 绝对路径

OUT_JSON = os.path.join(ROOT, "prep_report.json")
OUT_BLEND = os.path.join(ROOT, "congyu_welded.blend")

log = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
log["import"] = {"objects": len(meshes),
                 "verts": sum(len(o.data.vertices) for o in meshes),
                 "polys": sum(len(o.data.polygons) for o in meshes)}
if len(meshes) > 1:
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
mesh = bpy.context.object
mesh.name = "congyu_body"

# 焊 0.1mm + 重算法线（peek: 重合顶点 7609 / 绕向冲突 13 → 焊接是实操作）
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
nv0 = len(mesh.data.vertices)
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
log["weld"] = {"verts_before": nv0, "verts_after": len(mesh.data.vertices)}

import bmesh
bm = bmesh.new(); bm.from_mesh(mesh.data)
log["nonmanifold_edges"] = sum(1 for e in bm.edges if not e.is_manifold)
log["boundary_edges"] = sum(1 for e in bm.edges if e.is_boundary)
seen = set(); sizes = []
bm.verts.ensure_lookup_table()
for v in bm.verts:
    if v.tag: continue
    stack = [v]; n = 0
    while stack:
        w = stack.pop()
        if w.tag: continue
        w.tag = True; n += 1
        for e in w.link_edges:
            o = e.other_vert(w)
            if not o.tag: stack.append(o)
    sizes.append(n)
bm.free()
sizes.sort(reverse=True)
log["islands"] = {"count": len(sizes), "largest": sizes[:8],
                  "tiny_lt10": sum(1 for s in sizes if s < 10),
                  "tiny_lt100": sum(1 for s in sizes if s < 100),
                  "verts_in_tiny": sum(s for s in sizes if s < 100)}

co = np.empty(len(mesh.data.vertices) * 3)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)

L = {}
L["x_min"], L["x_max"] = float(co[:, 0].min()), float(co[:, 0].max())
L["y_min"], L["y_max"] = float(co[:, 1].min()), float(co[:, 1].max())
L["z_min"], L["z_max"] = float(co[:, 2].min()), float(co[:, 2].max())
L["height"] = L["z_max"] - L["z_min"]
L["arm_x_max"] = max(abs(L["x_min"]), abs(L["x_max"]))  # 指尖半臂展
log["bbox"] = L

# --- 手臂: 远端顶点簇 (|x| > 0.8*arm_x_max) 的 z 中心 = 手臂中轴 ≈ 肩高
far = co[np.abs(co[:, 0]) > 0.8 * L["arm_x_max"]]
L["arm_far_z_mean"] = float(far[:, 2].mean())
L["arm_far_z_std"] = float(far[:, 2].std())
band = co[np.abs(co[:, 2] - L["arm_far_z_mean"]) < 0.03]
hist, edges = np.histogram(np.abs(band[:, 0]), bins=40, range=(0, L["arm_x_max"]))
dens = hist / (edges[1] - edges[0]) / len(band)
gap = None
for i in range(5, len(dens) - 3):
    if dens[i] < 0.5 * np.median(dens[:i]) and dens[i+1] < 0.5 * np.median(dens[:i]):
        gap = float(edges[i]); break
L["torso_edge_x"] = gap  # 肩位 x (None 则用默认)
log["arm"] = {"far_verts": len(far), "band_verts": len(band), "torso_edge_x": gap}

# --- 颈/头: 身高带 x 宽度剖面. 颈 = 头与躯干之间的窄带
zs = np.arange(L["z_min"], L["z_max"], 0.02)
widths = []
for z0 in zs:
    sel = co[np.abs(co[:, 2] - (z0 + 0.01)) < 0.01]
    widths.append(float(np.ptp(sel[:, 0])) if len(sel) > 10 else 0.0)
L["z_width_profile"] = [[round(float(z), 3), round(float(w), 3)] for z, w in zip(zs, widths)]
upper = [(float(z), float(w)) for z, w in zip(zs, widths) if z > 0.5 * L["height"]]
neck = None
for i in range(2, len(upper) - 2):
    z, w = upper[i]
    if w < 0.35 * max(uw for _, uw in upper[:i]) and w < 0.6 * upper[i + 2][1]:
        neck = (float(z), float(w)); break
L["neck_z"] = neck[0] if neck else None
log["neck"] = neck

# --- 腿: 裙摆下两腿分离点. 丛雨穿短裙: 裙摆止于大腿, 膝/踝在裸露段
# 先扫 z 剖面找"双腿内缘"稳定带（|x| 双峰），再定髋/膝/踝
leg_rows = []
for z0 in np.arange(0.05, 0.60, 0.02):
    sel = co[np.abs(co[:, 2] - z0) < 0.01]
    ax = np.sort(np.abs(sel[:, 0]))
    pos = ax[ax > 0.005]
    # 内缘: 直方图第一个非零 bin
    inner = float(pos.min()) if len(pos) else 1.0
    leg_rows.append([round(float(z0), 3), round(inner, 3), int(len(sel))])
L["leg_inner_profile"] = leg_rows
log["leg_profile"] = "ok"

# --- y 向脸朝向粗判: 头部带 (z > neck_z) 内 y 分布不对称方向
if neck:
    head = co[co[:, 2] > neck[0]]
    L["head_y_mean"] = float(head[:, 1].mean())
    L["body_y_mean"] = float(co[:, 1].mean())

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("PREP_DONE", json.dumps({k: log[k] for k in log if k != "z_width_profile"}, ensure_ascii=False))
