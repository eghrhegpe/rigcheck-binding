# -*- coding: utf-8 -*-
"""原版 obj 三组对照样本导出：
A 原样（无 UV，852 壳）
B 加 UV（几何完全不变，用于证明 UV 无关）
C 体素重网格（闭合单壳，用于证明拓扑是唯一原因）
同时给出自动对齐（绕 Z 旋转）与拓扑统计。"""
import bpy, bmesh, numpy as np, json, os, math

SRC = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\生成源（tripo3d-p2）\智能网格\丛雨-和服1.obj"
OUT = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe"
NPZ = os.path.join(OUT, "congyu_mesh_bones.npz")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_obj():
    bpy.ops.wm.obj_import(filepath=SRC)
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if len(objs) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
    o = bpy.context.scene.objects[0]
    bpy.context.view_layer.objects.active = o
    return o


def mesh_arrays(o):
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mw = np.array(o.matrix_world, dtype=np.float64)
    co = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    co = np.hstack([co, np.ones((len(co), 1))]) @ mw.T
    tris = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int32)
    edges = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int64)
    bm.free()
    return co[:, :3], tris, edges


def topo(verts, tris, edges):
    n = len(verts)
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b in edges:
        ra, rb = find(int(a)), find(int(b))
        if ra != rb: parent[ra] = rb
    roots = {}
    for i in range(n): roots[find(i)] = roots.get(find(i), 0) + 1
    cnt = {}
    for a, b in edges:
        k = (int(min(a, b)), int(max(a, b)))
        cnt[k] = cnt.get(k, 0) + 1
    return dict(shells=len(roots), boundary=sum(1 for c in cnt.values() if c == 1),
                nonmanifold=sum(1 for c in cnt.values() if c > 2),
                edge_count=len(cnt),
                biggest_shell=max(roots.values()) if roots else 0)


def seg_dist(p, h, t):
    d = t - h; L = float((d * d).sum())
    if L < 1e-12:
        return np.linalg.norm(p - h, axis=1)
    u = np.clip(((p - h) @ d) / L, 0, 1)
    return np.linalg.norm(p - (h + u[:, None] * d), axis=1)


# 骨架
d = np.load(NPZ, allow_pickle=True)
bones_h = d["full_heads"].astype(np.float64)
bones_t = d["full_tails"].astype(np.float64)

reset()
o = import_obj()
V, T, E = mesh_arrays(o)
print("### imported verts", V.shape, "tris", T.shape)
print("### bbox", V.min(0).round(3), V.max(0).round(3))

# 自动对齐：绕 Z 试 4 个角度，取顶点到骨架平均距离最小
samp = V[:: max(1, len(V) // 2000)]
best = None
for deg in (0, 90, 180, 270):
    th = math.radians(deg)
    R = np.array([[math.cos(th), -math.sin(th), 0], [math.sin(th), math.cos(th), 0], [0, 0, 1]])
    Vr = samp @ R.T
    mn = np.full(len(Vr), 1e9)
    for h, t in zip(bones_h, bones_t):
        mn = np.minimum(mn, seg_dist(Vr, h, t))
    score = float(mn.mean())
    print(f"### rot {deg:3d} mean dist {score:.4f}")
    if best is None or score < best[0]:
        best = (score, deg, R)
score, deg, R = best
V = V @ R.T
print(f"### chosen rot {deg} mean {score:.4f}")

st = topo(V, T, E)
print("### TOPO A", json.dumps(st))
np.savez(os.path.join(OUT, "obj_A.npz"), verts=V.astype(np.float32),
         tris=T.astype(np.int32), edges=E.astype(np.int64))

# ---- B：加 UV，几何不变 ----
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.001)
bpy.ops.object.mode_set(mode='OBJECT')
V2, T2, E2 = mesh_arrays(o)
print("### B has uv layers:", [l.name for l in o.data.uv_layers])
print("### B verts identical:", np.array_equal(V, V2), " tris identical:", np.array_equal(T, T2),
      " edges identical:", np.array_equal(E, E2))
np.savez(os.path.join(OUT, "obj_B_uv.npz"), verts=V2.astype(np.float32),
         tris=T2.astype(np.int32), edges=E2.astype(np.int64))

# ---- C：体素重网格 ----
o.data.remesh_voxel_size = 0.008
o.data.remesh_voxel_adaptivity = 0.0
o.data.use_remesh_fix_poles = True
o.data.use_remesh_preserve_volume = True
bpy.ops.object.voxel_remesh()
bpy.context.view_layer.update()
V3, T3, E3 = mesh_arrays(o)
st3 = topo(V3, T3, E3)
print("### REMESH verts", V3.shape, "tris", T3.shape)
print("### TOPO C", json.dumps(st3))
print("### C bbox", V3.min(0).round(3), V3.max(0).round(3))
np.savez(os.path.join(OUT, "obj_C_remesh.npz"), verts=V3.astype(np.float32),
         tris=T3.astype(np.int32), edges=E3.astype(np.int64))
print("### DONE")
