"""芳乃：把**大袖下摆**两个孤岛从 thigh/pelvis 改绑到「自己的骨链」。

取证（2026-11-29）：
  交付网格 25,966 顶点 / 57 个连通块。其中两个 1,700+ 顶点的块**100% 绑在腿上**：
    island 25696 (n=1782, x −0.116..−0.076, z 0.474..0.580) → DEF-pelvis.R
    island 12772 (n=1775, x +0.099..+0.152, z 0.496..0.593) → DEF-thigh.L
  这两块在**腰/胯高度、贴着手臂外侧**——它们是**大袖的下摆**，
  heat 按「空间最近」把它们判给了腿（docs/200 的老坑：改权重救丛雨）。
  后果：手臂一甩，袖子不跟 → 腋下/肩部一带被拉长（angry 最坏边 18.96mm 在腋下）。

做法（借 `add_island_bones.py` 的思路，但按本件骨架与孤岛定制）：
  给每个袖子孤岛建一条 3 段骨链，根骨挂在对应的肩/上臂骨上，
  顶点沿链的轴向做线性过渡（相邻两段之间有过渡带）。

用法：blender -b --python fix_fangnai_sleeves.py -- <in.blend> <out.blend> <out.glb>
"""
import bpy
import sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
IN, OUT_BLEND, OUT_GLB = argv[0], argv[1], argv[2]
SEG = 3

bpy.ops.wm.open_mainfile(filepath=IN)
arm = next(o for o in bpy.data.objects
            if o.type == "ARMATURE" and any(b.name.startswith("DEF-") for b in o.data.bones))
mesh = max((o for o in bpy.data.objects if o.type == "MESH"
            and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)),
           key=lambda o: len(o.data.vertices))
print("RIG", arm.name, "MESH", mesh.name)

N = len(mesh.data.vertices)
par = list(range(N))


def find(a):
    while par[a] != a:
        par[a] = par[par[a]]
        a = par[a]
    return a


for e in mesh.data.edges:
    ra, rb = find(e.vertices[0]), find(e.vertices[1])
    if ra != rb:
        par[ra] = rb
lab = np.array([find(i) for i in range(N)])

co = np.empty(N * 3)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
mw = np.array(mesh.matrix_world)
wpos = co @ mw[:3, :3].T + mw[:3, 3]

dom = []
for v in mesh.data.vertices:
    best, bw = "", 0.0
    for g in v.groups:
        nm = mesh.vertex_groups[g.group].name
        if g.weight > bw:
            best, bw = nm, g.weight
    dom.append(best)
dom = np.array(dom, dtype=object)

# ---- 目标孤岛：腰/胯高度、贴手臂外侧、当前绑在腿/盆骨上的大块 ----
targets = []
for lab_id in set(lab.tolist()):
    sel = np.where(lab == lab_id)[0]
    if len(sel) < 800:
        continue
    bb = wpos[sel]
    zc = (bb[:, 2].min() + bb[:, 2].max()) / 2
    bc = {}
    for v in sel:
        bc[dom[v]] = bc.get(dom[v], 0) + 1
    top_bone = max(bc.items(), key=lambda kv: kv[1])[0]
    if top_bone.startswith("DEF-spine"):
        continue
    if not (0.40 < zc < 0.65):
        continue
    if bb[:, 0].min() > -0.08 and bb[:, 0].max() < 0.08:
        continue        # 中线附近的不动（裙摆/后领）
    # 排除混着手/臂的块（实测 island 10998 里含手：整块改绑 → hand 整族 0 权重，
    # glb_gate 报 EMPTY_CHAIN「这条链在引擎里不会动」）
    ARMISH = ("upper_arm", "forearm", "hand", "thumb", "f_index", "f_middle",
              "f_ring", "f_pinky", "palm", "shoulder")
    arm_share = sum(1 for v in sel if any(k in dom[v] for k in ARMISH)) / len(sel)
    if arm_share > 0.10:
        print(f"  skip island {lab_id}: 含手臂/手 {arm_share:.0%}，不动")
        continue
    if top_bone in ("DEF-pelvis.R", "DEF-pelvis.L", "DEF-thigh.L", "DEF-thigh.R",
                    "DEF-shin.L", "DEF-shin.R"):
        targets.append((int(lab_id), sel, top_bone, bb))
        print(f"  target island {lab_id}: n={len(sel)} dominant={top_bone} "
              f"x[{bb[:,0].min():+.3f},{bb[:,0].max():+.3f}] z[{bb[:,2].min():+.3f},{bb[:,2].max():+.3f}]")

if not targets:
    print("NO_TARGET")
    raise SystemExit(0)

# ---- 建骨链 ----
bpy.context.view_layer.objects.active = arm
for o in list(bpy.context.selected_objects):
    o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
amw_inv = arm.matrix_world.inverted()
created = []
for lab_id, sel, top_bone, bb in targets:
    # 根骨：孤岛在哪一侧的袖子 → 那侧的肩/上臂骨
    cx = (bb[:, 0].min() + bb[:, 0].max()) / 2
    side = "R" if cx < 0 else "L"
    root_name = f"DEF-shoulder.{side}"
    if root_name not in eb:
        root_name = f"DEF-upper_arm.{side}"
    rootb = eb[root_name]
    # 链轴：竖直向下（袖子往下垂），起点取根骨尾
    root_tail = arm.matrix_world @ rootb.tail
    top_z = bb[:, 2].max()
    bot_z = bb[:, 2].min()
    axis_pts = []
    for j in range(SEG + 1):
        f = j / SEG
        z = top_z + (bot_z - top_z) * f
        # x 随高度略微内收（袖子下摆比肩窄）
        w = f
        x = root_tail.x * (1 - w) + cx * w
        y = bb[:, 1].mean()
        axis_pts.append(Vector((x, y, z)))
    names = []
    prev = rootb
    for j in range(SEG):
        bn = f"DEF_sleeve{lab_id}_{j+1:02d}"
        b = eb.new(bn)
        b.head = amw_inv @ axis_pts[j]
        b.tail = amw_inv @ axis_pts[j + 1]
        b.parent = prev
        b.use_connect = False
        b.use_deform = True
        prev = b
        names.append(bn)
    created.append((lab_id, sel, names, root_name, bb))
    print(f"  +chain {root_name} -> {' -> '.join(names)}")
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 权重：沿链轴线性过渡 ----
for lab_id, sel, names, root_name, bb in created:
    zt, zb = bb[:, 2].max(), bb[:, 2].min()
    t = np.clip((zt - wpos[sel, 2]) / max(1e-9, zt - zb), 0, 1)
    s = t * SEG
    i0 = np.clip(np.floor(s).astype(int), 0, SEG - 1)
    frac = s - i0
    vgs = []
    for bn in names:
        vg = mesh.vertex_groups.get(bn) or mesh.vertex_groups.new(name=bn)
        vgs.append(vg)
    for vg in mesh.vertex_groups:
        if vg.name not in names:
            try:
                vg.remove(sel.tolist())
            except Exception:
                pass
    for j in range(SEG):
        idx = sel[i0 == j]
        if not len(idx):
            continue
        vgs[j].add(idx.tolist(), 1.0, "REPLACE")
        if j + 1 < SEG:
            for vi, ww in zip(idx.tolist(), frac[i0 == j].tolist()):
                if ww < 0.999:
                    vgs[j].add([vi], 1.0 - ww, "REPLACE")
                    vgs[j + 1].add([vi], ww, "REPLACE")
    print(f"  weights island {lab_id}: {len(sel)} verts -> {names}")

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED", OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
for o in [arm, mesh]:
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
                           export_skins=True, export_animations=True, export_def_bones=True,
                           export_influence_nb=4, export_yup=True, export_apply=False)
print("EXPORT", OUT_GLB)
