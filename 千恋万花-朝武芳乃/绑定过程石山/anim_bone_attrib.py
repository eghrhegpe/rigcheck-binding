"""动作超线边的**骨归因**：某段动作逐帧最坏形变是哪根骨拖出来的。

anim_probe 只给「最坏 mm + 超线边数」，不给「哪根骨」。
本脚本在同一口径（导出的 GLB 形态、边长绝对增量 mm）上把超线边按
**两端顶点的优势骨**归因，输出每段动作的骨排行。

用法：blender -b --python anim_bone_attrib.py -- <blend> <out.json> [step]
"""
import bpy
import sys
import json
import numpy as np
from collections import defaultdict

sys.path.insert(0, r"D:/GameDev/assets-3d-model/_rigcheck")
import riglib

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND = argv[0]
OUT = argv[1] if len(argv) > 1 else ""
STEP = int(argv[2]) if len(argv) > 2 else 1

bpy.ops.wm.open_mainfile(filepath=BLEND)
arm = next(o for o in bpy.data.objects
            if o.type == "ARMATURE" and any(b.name.startswith("DEF-") for b in o.data.bones))
meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(
    m.type == "ARMATURE" and m.object == arm for m in o.modifiers)]
print("ARM", arm.name, "MESH", [m.name for m in meshes])


def wmat(ob):
    return np.array(ob.matrix_world)


def xform(m, co):
    return co @ m[:3, :3].T + m[:3, 3]


parts = []
for ob in meshes:
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    edges = []
    for p in ob.data.polygons:
        vs = list(p.vertices)
        for i in range(len(vs)):
            edges.append((vs[i], vs[(i + 1) % len(vs)]))
    ed = np.array(sorted(set(edges)), dtype=np.int32)
    rest = np.linalg.norm(xform(wmat(ob), co[ed[:, 0]]) - xform(wmat(ob), co[ed[:, 1]]), axis=1)
    # 每顶点的优势骨
    dom = np.array([""] * len(ob.data.vertices), dtype=object)
    for v in ob.data.vertices:
        best, bw = "", 0.0
        for g in v.groups:
            nm = ob.vertex_groups[g.group].name
            if g.weight > bw:
                best, bw = nm, g.weight
        dom[v.index] = best
    parts.append(dict(ob=ob, co=co, ed=ed, rest=rest, dom=dom))

lo = np.full(3, np.inf)
hi = np.full(3, -np.inf)
for p in parts:
    w = xform(wmat(p["ob"]), p["co"])
    lo = np.minimum(lo, w.min(axis=0))
    hi = np.maximum(hi, w.max(axis=0))
gate = max(1.0, (hi[2] - lo[2]) * 1000.0 * 0.009)
print("gate_mm", round(gate, 2))

nla_map = {}
for t in getattr(arm.animation_data, "nla_tracks", []) or []:
    for st in t.strips:
        if st.action is not None:
            nla_map[st.action.name] = t.name


# 双重形变中和（parent_type=ARMATURE 会和 Armature 修改器叠加，
# 顶点被搬两次 → 读数凭空放大；riglib 的 neutralize_double_deform 就是干这个的）
_fixed = riglib.neutralize_double_deform(meshes)
if _fixed:
    print("DOUBLE_DEFORM 已中和:", _fixed)


def clear_pose(keep_mode=True):
    # 必须用 matrix_basis.identity()：手设 location/scale 不会清掉
    # rotation_quaternion，残留上一次动画的旋转 → 读数虚高（本次实测踩到）。
    riglib.clear_pose(arm, keep_mode=keep_mode)


report = {}
for act in list(bpy.data.actions):
    clear_pose()
    in_nla = act.name in nla_map
    if in_nla:
        arm.animation_data.action = None
        for t in arm.animation_data.nla_tracks:
            t.mute = (t.name != nla_map[act.name])
    else:
        for t in arm.animation_data.nla_tracks:
            t.mute = True
        arm.animation_data.action = act
    f0, f1 = (int(round(x)) for x in act.frame_range)
    bone_acc = defaultdict(float)
    bone_cnt = defaultdict(int)
    bone_bbox = {}
    worst = (0.0, None)
    for f in range(f0, f1 + 1, STEP):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for p in parts:
            ev = p["ob"].evaluated_get(dg).data
            pos = np.empty(len(ev.vertices) * 3)
            ev.vertices.foreach_get("co", pos)
            pos = xform(wmat(p["ob"]), pos.reshape(-1, 3))
            ln = np.linalg.norm(pos[p["ed"][:, 0]] - pos[p["ed"][:, 1]], axis=1)
            delta = (ln - p["rest"]) * 1000.0
            m = float(delta.max())
            if m > worst[0]:
                worst = (m, f)
            sel = delta > gate
            if not sel.any():
                continue
            mid = (pos[p["ed"][sel, 0]] + pos[p["ed"][sel, 1]]) * 0.5
            d0 = p["dom"][p["ed"][sel, 0]]
            d1 = p["dom"][p["ed"][sel, 1]]
            dv = delta[sel]
            for a, b, v, mp in zip(d0, d1, dv, mid):
                for bb in (a, b):
                    st = bone_bbox.setdefault(bb, [mp[0], mp[1], mp[2], mp[0], mp[1], mp[2], 0])
                    st[0] = min(st[0], mp[0]); st[1] = min(st[1], mp[1]); st[2] = min(st[2], mp[2])
                    st[3] = max(st[3], mp[0]); st[4] = max(st[4], mp[1]); st[5] = max(st[5], mp[2])
                    st[6] += 1
            for a, b, v in zip(d0, d1, dv):
                bone_acc[a] += v * 0.5
                bone_cnt[a] += 1
                bone_acc[b] += v * 0.5
                bone_cnt[b] += 1
    top = sorted(bone_acc.items(), key=lambda kv: -kv[1])[:10]
    report[act.name] = {
        "worst_mm": round(worst[0], 2), "worst_frame": worst[1],
        "frames": [f0, f1],
        "bones": [{"bone": k, "acc_mm": round(v, 1), "edges": bone_cnt[k],
                   "bbox": [round(x, 3) for x in bone_bbox.get(k, [0, 0, 0, 0, 0, 0, 0])]}
                  for k, v in top],
    }
    print(f"\nACTION {act.name}  worst={worst[0]:.2f}mm @f{worst[1]}")
    for k, v in top[:8]:
        bb = bone_bbox.get(k, [0]*7)
        print(f"    {k:<26} acc={v:8.1f}  over_edges={bone_cnt[k]}  "
              f"bbox x[{bb[0]:+.2f},{bb[3]:+.2f}] y[{bb[1]:+.2f},{bb[4]:+.2f}] z[{bb[2]:+.2f},{bb[5]:+.2f}]")

if OUT:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"blend": BLEND, "gate_mm": round(gate, 2), "actions": report},
                  fh, ensure_ascii=False, indent=1)
    print("WROTE", OUT)
