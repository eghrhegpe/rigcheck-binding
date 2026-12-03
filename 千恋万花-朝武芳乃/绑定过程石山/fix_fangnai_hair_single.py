"""芳乃：头发孤岛的「下半段」改绑到**单骨**（不加新骨）——试它能不能只掉撕裂、不引入新骨超线。

背景：`fix_fangnai_hair_chain.py` 的骨链方案在动作上更好（超线边 279→239），
但**新增的形变骨在单骨 ±45° 闸门上大退步**（最坏 139→294mm、超线姿态 205→253）——
长骨一转就撕，不划算。

本变体：同一批顶点（头发孤岛里 spine 权重>0.15 且 arm 权重<0.35 的），
**全部绑到 DEF-spine.006（头）**——整片头发跟头刚性运动 → 岛内无接缝、无新骨。

用法：blender -b --python fix_fangnai_hair_single.py -- <in.blend> <out.blend> <out.glb>
"""
import bpy
import sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
IN, OUT_BLEND, OUT_GLB = argv[0], argv[1], argv[2]
ISLAND = 20211
TARGET = "DEF-spine.006"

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

HEADISH = ("DEF-spine.006", "DEF-spine.005", "DEF-spine.004", "DEF-spine.003", "DEF-spine.002")
ARMISH = ("upper_arm", "forearm", "hand", "thumb", "f_index", "f_middle",
          "f_ring", "f_pinky", "palm", "shoulder")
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

sel_all = np.where(lab == ISLAND)[0]
sel = sel_all[(head_w[sel_all] > 0.15) & (arm_w[sel_all] < 0.35)]
print(f"island {ISLAND}: n={len(sel_all)} 选中 {len(sel)} → 全部绑 {TARGET}")
if not len(sel):
    raise SystemExit(1)

vg_t = mesh.vertex_groups.get(TARGET) or mesh.vertex_groups.new(name=TARGET)
for vg in mesh.vertex_groups:
    if vg.name != TARGET:
        try:
            vg.remove(sel.tolist())
        except Exception:
            pass
vg_t.add(sel.tolist(), 1.0, "REPLACE")
print("权重已写")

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
