# -*- coding: utf-8 -*-
"""导出丛雨 v3 的网格与骨架，供 autoskin_core.bind 使用。
输出 world-space 顶点/三角面/边 + 完整骨架 + deform 子集。"""
import bpy
import bmesh
import json
import os
import numpy as np

BLEND = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\congyu_rigged_v3.blend"
OUT = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe"
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)

mesh_obj = bpy.data.objects["congyu_body"]
arm_obj = bpy.data.objects["Congyu_Rig_V1"]

# ---- 网格：base mesh 的 world 坐标 ----
bm = bmesh.new()
bm.from_mesh(mesh_obj.data)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
bmesh.ops.triangulate(bm, faces=bm.faces[:])

mw = np.array(mesh_obj.matrix_world, dtype=np.float64)
co = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
co_h = np.hstack([co, np.ones((len(co), 1))])
verts_world = (co_h @ mw.T)[:, :3].astype(np.float32)

tris = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int32)

edges = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int64)
bm.free()

# ---- 骨架 ----
aw = np.array(arm_obj.matrix_world, dtype=np.float64)
bones = list(arm_obj.data.bones)
idx = {b.name: i for i, b in enumerate(bones)}

heads_local = np.array([b.head_local[:] for b in bones], dtype=np.float64)
tails_local = np.array([b.tail_local[:] for b in bones], dtype=np.float64)


def to_world(p):
    h = np.hstack([p, np.ones((len(p), 1))])
    return (h @ aw.T)[:, :3]


heads_w = to_world(heads_local).astype(np.float32)
tails_w = to_world(tails_local).astype(np.float32)

full_names = [b.name for b in bones]
full_parent = np.array([idx[b.parent.name] if b.parent else -1 for b in bones], dtype=np.int64)
full_deform = np.array([b.use_deform for b in bones], dtype=bool)
full_segments = np.stack([heads_w, tails_w], axis=1).astype(np.float32)  # (N,2,3)

# deform 子集
sub_idx = np.where(full_deform)[0]
bone_names_sub = [full_names[i] for i in sub_idx]
heads_sub = heads_w[sub_idx]
tails_sub = tails_w[sub_idx]
# 子集内 parent：若父骨不在子集，则找最近的在子集的祖先；没有则 -1
pos_in_sub = {int(g): k for k, g in enumerate(sub_idx)}
parent_sub = []
for g in sub_idx:
    p = full_parent[g]
    while p != -1 and int(p) not in pos_in_sub:
        p = full_parent[p]
    parent_sub.append(int(pos_in_sub[int(p)]) if p != -1 else -1)
parent_sub = np.array(parent_sub, dtype=np.int64)

np.savez(os.path.join(OUT, "congyu_mesh_bones.npz"),
         verts=verts_world, tris=tris, edges=edges,
         bone_names=np.array(bone_names_sub, dtype=object),
         heads=heads_sub, tails=tails_sub, parent_idx=parent_sub,
         full_names=np.array(full_names, dtype=object),
         full_parent=full_parent, full_deform=full_deform, full_segments=full_segments,
         full_heads=heads_w, full_tails=tails_w)

print("### EXPORT OK")
print("verts", verts_world.shape, "tris", tris.shape, "edges", edges.shape)
print("full bones", len(full_names), "deform", len(bone_names_sub))
print("deform names:", bone_names_sub[:10], "...")
print("bbox", verts_world.min(0), verts_world.max(0))
