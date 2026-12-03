"""鞍马小春 预处理+landmark 测量: 导入 OBJ → 焊 0.1mm(保险,peek 已干净) → 重算法线 → 非流形/连通块读数 → 关节 landmark 提取.

模型姿态: T-pose, 手臂沿 ±X, 脸朝 -Y (mesh_render v0_left 实证), 脚在 z_min.
输出: prep_report.json (喂给 rig_koharu.py 的摆位数字) + koharu_welded.blend
"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = argv[0]
ROOT = argv[1]  # .work 目录, 绝对路径

OUT_JSON = os.path.join(ROOT, "prep_report.json")
OUT_BLEND = os.path.join(ROOT, "koharu_welded.blend")

log = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
log["import"] = {"objects": len(meshes),
                 "verts": sum(len(o.data.vertices) for o in meshes),
                 "polys": sum(len(o.data.polygons) for o in meshes)}
# 多对象合并成一个(小春 peek 显示 2 连通块, 可能拆成 2 个对象)
if len(meshes) > 1:
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
mesh = bpy.context.object
mesh.name = "koharu_body"

# 焊 0.1mm + 重算法线 (peek: 重合顶点 0 / 绕向冲突 0 → 预期空操作, 留作记录)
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
log["islands"] = {"count": len(sizes), "largest": sizes[:5],
                  "tiny_lt10": sum(1 for s in sizes if s < 10)}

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
# 手臂中轴带内, 躯干边缘: 柱密度 |x| 直方图找管起点
band = co[np.abs(co[:, 2] - L["arm_far_z_mean"]) < 0.03]
hist, edges = np.histogram(np.abs(band[:, 0]), bins=40, range=(0, L["arm_x_max"]))
# 躯干+袖是宽平台, 手臂管是窄带: 从内向外第一个持续低密度区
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
# 头: 上半段最宽处; 颈 = 头下方的局部最窄
upper = [(float(z), float(w)) for z, w in zip(zs, widths) if z > 0.5 * L["height"]]
# 颈候选: 在 z>0.6*height 区间找宽度极小值
neck = None
for i in range(2, len(upper) - 2):
    z, w = upper[i]
    if w < 0.35 * max(uw for _, uw in upper[:i]) and w < 0.6 * upper[i + 2][1]:
        neck = (float(z), float(w)); break
L["neck_z"] = neck[0] if neck else None
log["neck"] = neck

# --- 腿: 腰带内两腿分离点 (min|x| 内缘)
waist = co[(co[:, 2] > 0.30) & (co[:, 2] < 0.55)]
if len(waist):
    inner = []
    for z0 in np.arange(0.30, 0.55, 0.02):
        sel = waist[np.abs(waist[:, 2] - z0) < 0.01]
        ax = np.abs(sel[:, 0])
        pos = ax[ax > 0.005]
        inner.append([float(z0), float(pos.min()) if len(pos) else 1.0])
    L["leg_inner_profile"] = [[a, round(b, 3)] for a, b in inner]
    # 膝/踝粗估: 腿管最窄高度
    log["leg_profile"] = inner and "ok"

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("PREP_DONE", json.dumps({k: log[k] for k in log if k != "z_width_profile"}, ensure_ascii=False))
