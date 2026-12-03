"""芳乃：补发尾骨链的**软边界**版本（对 505 硬切版的反证实验）。

与 .work/fix_fangnai_hair_chain.py 的唯一差别在权重段：
  原版：选中顶点 **remove 掉所有其他组**，只留骨链 → 边界 0/1 突变 → ±45° 时 147 条边 >2× gate（单骨最坏 292mm）
  本版：不 remove。按「到未选中顶点的环数 R」算 alpha=clamp(ring/R,0,1)：
        alpha=0 的边界顶点保留原始 spine 权重，alpha=1 的深处才完全交给骨链，
        中间带把原来权重乘 (1-alpha)、骨链权重乘 alpha → 边界连续。

用法：blender -b --python fix_hair_chain_blend.py -- <in.blend> <out.blend> <out.glb> [--island N] [--seg N] [--band R]
"""
import bpy
import sys
import numpy as np
from collections import defaultdict, deque
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
IN, OUT_BLEND, OUT_GLB = argv[0], argv[1], argv[2]


def opt(name, dflt):
    return float(argv[argv.index(name) + 1]) if name in argv else dflt


ISLAND = int(opt("--island", 20211))
SEG = int(opt("--seg", 2))
BAND = int(opt("--band", 5))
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

HEADISH = ("DEF-spine.006", "DEF-spine.005", "DEF-spine.004", "DEF-spine.003", "DEF-spine.002")
ARMISH = ("upper_arm", "forearm", "hand", "thumb", "f_index", "f_middle", "f_ring", "f_pinky", "palm", "shoulder")
vg_index = {g.index: g.name for g in mesh.vertex_groups}
head_w = np.zeros(N)
arm_w = np.zeros(N)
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
print(f"island {ISLAND}: n={len(sel_all)} 选中 {len(sel)}")
if len(sel) == 0:
    print("NO_HEAD_VERT")
    raise SystemExit(1)

bb = wpos[sel]
ztop, zbot = bb[:, 2].max(), bb[:, 2].min()

pts = []
for j in range(SEG + 1):
    f = j / SEG
    z = ztop + (zbot - ztop) * f
    band = sel[np.abs(wpos[sel, 2] - z) < (ztop - zbot) / SEG * 0.6]
    if len(band) == 0:
        band = sel[np.argsort(np.abs(wpos[sel, 2] - z))[:50]]
    pts.append(Vector((float(wpos[band, 0].mean()), float(wpos[band, 1].mean()), float(z))))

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
print("chain:", ROOT, "->", " -> ".join(names))

# ---------- 软边界：到「未选中顶点」的环距 ----------
adj = defaultdict(list)
for e in mesh.data.edges:
    a, b = e.vertices
    adj[a].append(b)
    adj[b].append(a)
sel_set = set(sel.tolist())
dist = {}
dq = deque()
for v in sel_all.tolist():
    if v not in sel_set:
        dist[v] = 0
        dq.append(v)
while dq:
    v = dq.popleft()
    for nb in adj[v]:
        if nb not in dist:
            dist[nb] = dist[v] + 1
            dq.append(nb)
alpha = np.array([min(1.0, dist.get(int(v), BAND) / float(BAND)) for v in sel])
print(f"alpha: 0 的 {int((alpha <= 0).sum())} 个 / 满 1 的 {int((alpha >= 1).sum())} 个 / 中间 {int(((alpha > 0) & (alpha < 1)).sum())} 个")

# ---------- 权重：保留原组 × (1-alpha)，骨链 × alpha ----------
vgs = [mesh.vertex_groups.get(bn) or mesh.vertex_groups.new(name=bn) for bn in names]
t = np.clip((ztop - wpos[sel, 2]) / max(1e-9, ztop - zbot), 0, 1)
s = t * SEG
i0 = np.clip(np.floor(s).astype(int), 0, SEG - 1)
frac = s - i0

moved = 0
for k, vi in enumerate(sel.tolist()):
    al = float(alpha[k])
    if al <= 0:
        continue  # 边界顶点原样保留
    v = mesh.data.vertices[vi]
    snap = [(g.group, g.weight) for g in v.groups if vg_index.get(g.group, "") not in names]
    for gi, gw in snap:
        mesh.vertex_groups[gi].add([vi], gw * (1.0 - al), "REPLACE")
    j = int(i0[k])
    if j + 1 < SEG and frac[k] < 0.999:
        vgs[j].add([vi], al * (1.0 - float(frac[k])), "REPLACE")
        vgs[j + 1].add([vi], al * float(frac[k]), "REPLACE")
    else:
        vgs[j].add([vi], al, "REPLACE")
    moved += 1
print(f"soft-blend: {moved} 顶点参与过渡（band={BAND} 环）")

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED", OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
for o in (arm, mesh):
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
                          export_skins=True, export_animations=True, export_def_bones=True,
                          export_influence_nb=4, export_yup=True, export_apply=False)
print("EXPORT", OUT_GLB)
