"""看某段动作某一帧的**最坏边**到底长什么样（位置 + 两端优势骨）。

用法：blender -b --python worst_edges.py -- <blend> <action> <frame> [out.json]
"""
import bpy
import sys
import json
import numpy as np

sys.path.insert(0, r"D:/GameDev/assets-3d-model/_rigcheck")
import riglib

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND, ACT, FR = argv[0], argv[1], int(argv[2])
OUT = argv[3] if len(argv) > 3 else ""

bpy.ops.wm.open_mainfile(filepath=BLEND)
arm = next(o for o in bpy.data.objects
            if o.type == "ARMATURE" and any(b.name.startswith("DEF-") for b in o.data.bones))
meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(
    m.type == "ARMATURE" and m.object == arm for m in o.modifiers)]
riglib.neutralize_double_deform(meshes)

nla_map = {}
for t in getattr(arm.animation_data, "nla_tracks", []) or []:
    for st in t.strips:
        if st.action is not None:
            nla_map[st.action.name] = t.name

# ---- 连通块（岛）标记：顶点按共享边做并查集 ----
def islands(ob):
    import collections
    n = len(ob.data.vertices)
    par = list(range(n))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in ob.data.edges:
        a, b = e.vertices
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
    return [find(i) for i in range(n)]


parts = []
lo = np.full(3, np.inf)
hi = np.full(3, -np.inf)
for ob in meshes:
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    ed = np.empty(len(ob.data.edges) * 2, dtype=np.int32)
    ob.data.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    mw = np.array(ob.matrix_world)
    rest = np.linalg.norm(mw[:3, :3] @ (co[ed[:, 0]] - co[ed[:, 1]]).T, axis=0).T
    dom = []
    for v in ob.data.vertices:
        best, bw = "", 0.0
        for g in v.groups:
            nm = ob.vertex_groups[g.group].name
            if g.weight > bw:
                best, bw = nm, g.weight
        dom.append(best)
    dom = np.array(dom, dtype=object)
    parts.append(dict(ob=ob, co=co, ed=ed, rest=rest, dom=dom, isl=np.array(islands(ob), dtype=np.int64)))
    w = co @ mw[:3, :3].T + mw[:3, 3]
    lo = np.minimum(lo, w.min(axis=0))
    hi = np.maximum(hi, w.max(axis=0))
gate = max(1.0, (hi[2] - lo[2]) * 1000.0 * 0.009)

riglib.clear_pose(arm, keep_mode=True)
arm.animation_data.action = None
for t in arm.animation_data.nla_tracks:
    t.mute = (t.name != nla_map.get(ACT, t.name))
bpy.context.scene.frame_set(FR)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

rows = []
for p in parts:
    ev = p["ob"].evaluated_get(dg).data
    pos = np.empty(len(ev.vertices) * 3)
    ev.vertices.foreach_get("co", pos)
    mw = np.array(p["ob"].matrix_world)
    pos = pos.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    ln = np.linalg.norm(pos[p["ed"][:, 0]] - pos[p["ed"][:, 1]], axis=1)
    delta = (ln - p["rest"]) * 1000.0
    mid = (pos[p["ed"][:, 0]] + pos[p["ed"][:, 1]]) * 0.5
    order = np.argsort(-delta)
    for i in order[:40]:
        rows.append({
            "mm": round(float(delta[i]), 2),
            "rest_mm": round(float(p["rest"][i]) * 1000, 2),
            "pos": [round(float(x), 4) for x in mid[i]],
            "bones": [p["dom"][p["ed"][i, 0]], p["dom"][p["ed"][i, 1]]],
            "island": int(p["isl"][p["ed"][i, 0]]),
        })

# ---- 涉及超线边的连通块（岛）画像 ----
from collections import defaultdict
for p in parts:
    ev = p["ob"].evaluated_get(dg).data
    pos = np.empty(len(ev.vertices) * 3)
    ev.vertices.foreach_get("co", pos)
    mw = np.array(p["ob"].matrix_world)
    pos = pos.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    ln = np.linalg.norm(pos[p["ed"][:, 0]] - pos[p["ed"][:, 1]], axis=1)
    delta = (ln - p["rest"]) * 1000.0
    sel = delta > gate
    if not sel.any():
        continue
    isl_all = p["isl"][p["ed"][:, 0]]   # 每条边的岛号（按边索引对齐）
    agg = defaultdict(lambda: {"n": 0, "acc": 0.0, "bbox": None, "bones": defaultdict(int)})
    for i in np.where(sel)[0]:
        a = agg[int(isl_all[i])]
        a["n"] += 1
        a["acc"] += float(delta[i])
        mid = (pos[p["ed"][i, 0]] + pos[p["ed"][i, 1]]) * 0.5
        bb = a["bbox"]
        if bb is None:
            a["bbox"] = [mid[0], mid[1], mid[2], mid[0], mid[1], mid[2]]
        else:
            for k in range(3):
                bb[k] = min(bb[k], mid[k]); bb[k + 3] = max(bb[k + 3], mid[k])
        a["bones"][p["dom"][p["ed"][i, 0]]] += 1
    for k, a in sorted(agg.items(), key=lambda kv: -kv[1]["acc"])[:8]:
        bb = a["bbox"]
        top = ", ".join(f"{b}:{c}" for b, c in sorted(a["bones"].items(), key=lambda kv: -kv[1])[:4])
        print(f"  ISLAND {k}: over_edges={a['n']} acc={a['acc']:.0f} "
              f"bbox x[{bb[0]:+.3f},{bb[3]:+.3f}] y[{bb[1]:+.3f},{bb[4]:+.3f}] z[{bb[2]:+.3f},{bb[5]:+.3f}]  {top}")

print("gate", round(gate, 2), "frame", FR, "action", ACT)
for r in rows[:25]:
    print(f"  {r['mm']:7.2f}mm  rest={r['rest_mm']:6.2f}  pos={r['pos']}  {r['bones']}")
if OUT:
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"action": ACT, "frame": FR, "gate_mm": round(gate, 2), "edges": rows},
                  f, ensure_ascii=False, indent=1)
    print("WROTE", OUT)
