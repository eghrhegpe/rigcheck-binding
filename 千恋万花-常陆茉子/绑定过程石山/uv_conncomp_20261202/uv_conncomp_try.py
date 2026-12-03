"""按 3D 连通域逐块 unwrap 的可行性试验（2026-12-02）

输入：已焊 OBJ（默认私服 v4 welded）
做法：每个 3D 连通壳选中 → 新建 UV 层上 `uv.unwrap` → 数每个壳内的 UV 岛。
输出：JSON（壳数/每壳岛数/失败壳）+ 带新 UV 的 OBJ（可选）。
用法：
  blender -b --python uv_conncomp_try.py -- --src x_welded.obj --out-json r.json [--out-obj y.obj]
"""
import bpy
import bmesh
import json
import os
import sys
from pathlib import Path

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


src = arg("--src")
out_json = arg("--out-json")
out_obj = arg("--out-obj")
if not src or not out_json:
    raise SystemExit("need --src and --out-json")

sys.path.insert(0, str(Path(r"D:\GameDev\assets-3d-model\_rigcheck")))
import riglib  # noqa: E402

meshes, _, _ = riglib.import_model(src)
meshes = [o for o in meshes if o.type == "MESH"]
if not meshes:
    raise SystemExit("no mesh")
if len(meshes) > 1:
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
me = ob.data

# 新 UV 层（保留原 UV 作对照）
uv = me.uv_layers.new(name="conncomp_try")
me.uv_layers.active = uv

# ---- 3D 连通壳（按边邻接） ----
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
visited = set()
comps = []
for v in bm.verts:
    if v.index in visited:
        continue
    stack = [v]
    visited.add(v.index)
    comp = []
    while stack:
        vv = stack.pop()
        comp.append(vv.index)
        for e in vv.link_edges:
            ov = e.other_vert(vv)
            if ov.index not in visited:
                visited.add(ov.index)
                stack.append(ov)
    comps.append(sorted(comp))

vert_comp = {}
for ci, comp in enumerate(comps):
    for vi in comp:
        vert_comp[vi] = ci
comp_faces = {ci: [] for ci in range(len(comps))}
for p in me.polygons:
    comp_faces[vert_comp[p.vertices[0]]].append(p.index)

# 每壳的边界/非流形边数
comp_edges = {ci: {"boundary": 0, "nonmanifold": 0} for ci in range(len(comps))}
for e in bm.edges:
    ci = vert_comp[e.verts[0].index]
    if e.is_boundary:
        comp_edges[ci]["boundary"] += 1
    if not e.is_manifold:
        comp_edges[ci]["nonmanifold"] += 1
bm.free()


def uv_islands_in_faces(face_ids):
    """在 active UV 层上数选定面的 UV 岛（角键 = 顶点索引 + round(uv,4)）。"""
    layer = me.uv_layers.active
    if layer is None:
        return None
    uvdata = layer.data
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    loops = []
    for pi in face_ids:
        p = me.polygons[pi]
        ls = [p.loop_start + j for j in range(p.loop_total)]
        if not ls or max(ls) >= len(uvdata):
            continue
        loops.extend(ls)
        for i in range(len(ls)):
            union(ls[i], ls[(i + 1) % len(ls)])
    keymap = {}
    for li in loops:
        vi = me.loops[li].vertex_index
        u, v = uvdata[li].uv
        k = (vi, round(u, 4), round(v, 4))
        if k in keymap:
            union(keymap[k], li)
        else:
            keymap[k] = li
    return len({find(li) for li in loops}) if loops else 0


results = []
for ci, comp in enumerate(comps):
    faces = comp_faces[ci]
    if not faces:
        continue
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in me.polygons:
        p.select = False
    for e in me.edges:
        e.select = False
    for v in me.vertices:
        v.select = False
    for vi in comp:
        me.vertices[vi].select = True
    for pi in faces:
        me.polygons[pi].select = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    err = None
    try:
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {e}"
    try:
        bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass
    n_isl = uv_islands_in_faces(faces) if err is None else None
    results.append({
        "component": ci,
        "verts": len(comp),
        "faces": len(faces),
        "boundary_edges": comp_edges[ci]["boundary"],
        "nonmanifold_edges": comp_edges[ci]["nonmanifold"],
        "unwrap_error": err,
        "uv_islands": n_isl,
    })

ok = [r for r in results if r["uv_islands"] is not None]
summary = {
    "src": src,
    "components": len(comps),
    "components_with_faces": len(results),
    "unwrap_failed": sum(1 for r in results if r["unwrap_error"]),
    "total_uv_islands_after": sum(r["uv_islands"] or 0 for r in results),
    "single_island_components": sum(1 for r in ok if r["uv_islands"] == 1),
    "multi_island_components": sum(1 for r in ok if r["uv_islands"] and r["uv_islands"] > 1),
    "components": results,
}
Path(out_json).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
print("CONNCOMP", json.dumps({k: v for k, v in summary.items() if k != "components"}, ensure_ascii=False))

if out_obj:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.wm.obj_export(filepath=os.path.abspath(out_obj), export_uv=True,
                          export_normals=True, export_materials=False)
    print("saved", out_obj)
