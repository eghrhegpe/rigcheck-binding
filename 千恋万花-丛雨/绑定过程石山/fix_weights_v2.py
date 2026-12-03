"""丛雨 v2: 给 heat 漏掉的离散小岛补权重（无权重顶点 → 空间最近形变骨，权重 1.0）。

v1 交付 BLOCKED：478 个顶点（z 0.86–0.97，头部区一撮离散头发/呆毛岛）heat 未解出权重，
.blend 侧 check_bind weighted<verts → no-weights → BLOCKED（GLB 侧给 neutral_bone 掩盖了）。
本件是**未绑定的生成件**（正在绑），补权重属绑定阶段正常操作，非「动已绑资产」。
无发丝二级骨（设计决定），头部区小岛归最近形变骨即 DEF-spine.006(头)。
输出 congyu_rigged_v2.blend / .glb。
"""
import bpy, json, os
import numpy as np

ROOT = "D:/GameDev/assets-3d-model/千恋万花-丛雨/.work"
SRC = os.path.join(ROOT, "congyu_rigged_v1_noface.blend")
OUT_BLEND = os.path.join(ROOT, "congyu_rigged_v2.blend")
OUT_GLB = os.path.join(ROOT, "congyu_rigged_v2.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
mesh = [o for o in bpy.data.objects if o.type == "MESH"][0]
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
# 选「网格修改器真正指向」的那个骨架（文件里 metarig 与 rig 并存）
rig = None
for m in mesh.modifiers:
    if m.type == "ARMATURE" and m.object:
        rig = m.object; break
if rig is None:
    rig = max(arms, key=lambda a: sum(1 for b in a.data.bones if b.use_deform))
print("V2 rig=", rig.name, "arms_in_file=", [a.name for a in arms])

# 形变骨：use_deform 且已有同名顶点组（ARMATURE_AUTO 建的组），避免新建引擎不认的组
existing = {g.name for g in mesh.vertex_groups}
deform = [b for b in rig.data.bones if b.use_deform and b.name in existing]
segs = []
for b in deform:
    h = rig.matrix_world @ b.head_local
    t = rig.matrix_world @ b.tail_local
    segs.append((b.name, np.array(h), np.array(t)))
names = [s[0] for s in segs]
H = np.array([s[1] for s in segs]); T = np.array([s[2] for s in segs])

co = np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get("co", co); co = co.reshape(-1,3)
mw = np.array(rig.matrix_world)
co_world = co @ mw[:3,:3].T + mw[:3,3]

unw = [i for i,v in enumerate(mesh.data.vertices) if not any(g.weight>0.001 for g in v.groups)]
print("V2 unweighted_before=", len(unw), "deform_bones=", len(names))

# 点到线段最近距离，挑最近骨
def nearest(p):
    d = T - H
    l2 = (d*d).sum(axis=1)
    l2[l2==0] = 1e-9
    tt = np.clip(((p-H)*d).sum(axis=1)/l2, 0, 1)
    proj = H + tt[:,None]*d
    dist = np.linalg.norm(proj - p, axis=1)
    return names[int(np.argmin(dist))], float(dist.min())

assign = {}
worstd = 0.0
for i in unw:
    bn, dd = nearest(co_world[i])
    assign.setdefault(bn, []).append(i)
    worstd = max(worstd, dd)
print("V2 assigned_bones=", {k: len(v) for k,v in assign.items()}, "worst_dist=%.3f" % worstd)

vg = {n: (mesh.vertex_groups.get(n) or mesh.vertex_groups.new(name=n)) for n in assign}
for bn, idxs in assign.items():
    vg[bn].add(idxs, 1.0, "REPLACE")

counts = [sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
print("V2 unweighted_after=", counts.count(0), "over4=", sum(1 for c in counts if c>4))

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("V2_DONE", os.path.getsize(OUT_GLB), "bytes")
