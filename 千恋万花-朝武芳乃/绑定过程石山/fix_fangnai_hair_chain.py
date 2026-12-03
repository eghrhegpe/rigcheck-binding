"""芳乃：给**头发孤岛**补一条自己的骨链（根在头骨），消掉「发尾跨颈关节」的撕裂。

取证（2026-11-29）：
  交付网格 25,966 顶点 / 57 连通块。头发是独立的几何块：
    island 20211  n=3089  z 0.493..0.998  优势骨 spine.006(头) 1730 / forearm.L 594 / spine.005 216
    island 16878  n=1463  z 0.775..0.957  优势骨 spine.006 1117（刘海）
  发尾一路垂到腰（z 0.49），**跨过了颈关节**；最坏超线边就出现在
  「spine.002(胸) ↔ spine.005(颈)」的接缝上（pos ≈ (0.008, −0.045, 0.749)，
  边长 14.3mm 被拉到 20.7mm）——发尾在颈后被胸和颈两个骨各拉一半。

做法（`add_island_bones.py` 的思路，按本件定制）：
  沿头发主轴（头顶 → 发尾）建 4 段骨链，根骨 = DEF-spine.006（头），
  顶点按沿链参数线性分给相邻两段（有过渡带）→ 整条发尾跟着头走，不再有接缝。

用法：blender -b --python fix_fangnai_hair_chain.py -- <in.blend> <out.blend> <out.glb> [--island 20211] [--seg 4]
"""
import bpy
import sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
IN, OUT_BLEND, OUT_GLB = argv[0], argv[1], argv[2]


def opt(name, dflt):
    return float(argv[argv.index(name) + 1]) if name in argv else dflt


ISLAND = int(opt("--island", 20211))
SEG = int(opt("--seg", 4))
ROOT = str(opt("--root", "DEF-spine.006"))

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

sel_all = np.where(lab == ISLAND)[0]
if len(sel_all) == 0:
    print("ISLAND_NOT_FOUND", ISLAND)
    raise SystemExit(1)
# 只取「本来就被头/颈骨主导」的顶点做改绑：
# 这个孤岛里混着手臂/手的部分（实测 594 顶点绑在 forearm.L 上），
# 整岛改绑会把**手整族权重清零** → glb_gate 报 EMPTY_CHAIN。
HEADISH = ("DEF-spine.006", "DEF-spine.005", "DEF-spine.004", "DEF-spine.003", "DEF-spine.002")
ARMISH = ("upper_arm", "forearm", "hand", "thumb", "f_index", "f_middle", "f_ring", "f_pinky", "palm", "shoulder")
vg_index = {g.index: g.name for g in mesh.vertex_groups}
head_w = np.zeros(len(mesh.data.vertices))
arm_w = np.zeros(len(mesh.data.vertices))
for v in mesh.data.vertices:
    s = a = 0.0
    for g in v.groups:
        nm = vg_index.get(g.group, "")
        if nm in HEADISH:
            s += g.weight
        if any(k in nm for k in ARMISH):
            a += g.weight
    head_w[v.index] = s
    arm_w[v.index] = a
sel = sel_all[(head_w[sel_all] > 0.15) & (arm_w[sel_all] < 0.35)]
print(f"island {ISLAND}: n={len(sel_all)}  其中 spine 权重>0.15 且 arm 权重<0.35 的 {len(sel)} 个")
if len(sel) == 0:
    print("NO_HEAD_VERT")
    raise SystemExit(1)
bb = wpos[sel]
print(f"island {ISLAND}: n={len(sel)} x[{bb[:,0].min():+.3f},{bb[:,0].max():+.3f}] "
      f"y[{bb[:,1].min():+.3f},{bb[:,1].max():+.3f}] z[{bb[:,2].min():+.3f},{bb[:,2].max():+.3f}]")

# 链轴：沿高度从高到低，每段取该高度带内的质心（跟随马尾的实际路径）
ztop, zbot = bb[:, 2].max(), bb[:, 2].min()
pts = []
for j in range(SEG + 1):
    f = j / SEG
    z = ztop + (zbot - ztop) * f
    band = sel[np.abs(wpos[sel, 2] - z) < (ztop - zbot) / SEG * 0.6]
    if len(band) == 0:
        band = sel[np.argsort(np.abs(wpos[sel, 2] - z))[:50]]
    pts.append(Vector((float(wpos[band, 0].mean()), float(wpos[band, 1].mean()), float(z))))
    print(f"  chain pt{j}: {tuple(round(x,4) for x in pts[-1])}")

bpy.context.view_layer.objects.active = arm
for o in list(bpy.context.selected_objects):
    o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
rootb = eb.get(ROOT)
if rootb is None:
    print("ROOT_MISSING", ROOT)
    raise SystemExit(1)
amw_inv = arm.matrix_world.inverted()
names = []
prev = rootb
for j in range(SEG):
    bn = f"DEF_hair{ISLAND}_{j+1:02d}"
    b = eb.new(bn)
    b.head = amw_inv @ pts[j]
    b.tail = amw_inv @ pts[j + 1]
    b.parent = prev
    b.use_connect = False
    b.use_deform = True
    prev = b
    names.append(bn)
bpy.ops.object.mode_set(mode="OBJECT")
print("  chain:", ROOT, "->", " -> ".join(names))

# 权重：按沿链参数（z 归一）线性分配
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
t = np.clip((ztop - wpos[sel, 2]) / max(1e-9, ztop - zbot), 0, 1)
s = t * SEG
i0 = np.clip(np.floor(s).astype(int), 0, SEG - 1)
frac = s - i0
for j in range(SEG):
    m = i0 == j
    idx = sel[m]
    if not len(idx):
        continue
    vgs[j].add(idx.tolist(), 1.0, "REPLACE")
    if j + 1 < SEG:
        for vi, ww in zip(idx.tolist(), frac[m].tolist()):
            if ww < 0.999:
                vgs[j].add([vi], 1.0 - ww, "REPLACE")
                vgs[j + 1].add([vi], ww, "REPLACE")
print("  weights:", len(sel), "verts ->", names)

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
