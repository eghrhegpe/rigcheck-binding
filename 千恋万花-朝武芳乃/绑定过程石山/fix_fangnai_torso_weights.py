"""芳乃：把「躯干中线带」上的**手臂/肩部权重**清掉，只留 spine 链。

为什么（2026-11-29 取证）：
  动作超线边归因（`.work/anim_bone_attrib.py`）显示 angry/agree/afraid 的最坏边
  集中在**后颈一小条**（z≈0.749, y≈−0.045, x≈0.008）与肩窝：
  那里的顶点权重是 spine.002 0.138 / spine.005 0.138 / shoulder.R 0.122 /
  upper_arm.R 0.102 / **upper_arm.L 0.098** —— 一颗在后背中线上的顶点，
  **两边的手臂都挂着 10% 权重**（大袖垂在背后，heat 按空间最近给了手臂）。
  动作里手臂一甩，这圈顶点就被两边手臂拽着走 → 边被拉长 20mm（gate 9mm）。

做法（只动权重，不动拓扑、不加骨）：
  取「躯干中线带」= 相对 spine 链中线的 |x| 小、且在肩/颈高度上的顶点，
  把它们的非 spine 权重清零后重新归一。

用法：blender -b --python fix_fangnai_torso_weights.py -- <in.blend> <out.blend> <out.glb> [--x 0.025] [--z0 0.70] [--z1 0.80]
"""
import bpy
import sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
IN, OUT_BLEND, OUT_GLB = argv[0], argv[1], argv[2]


def opt(name, dflt):
    if name in argv:
        return float(argv[argv.index(name) + 1])
    return dflt


XW = opt("--x", 0.025)
Z0 = opt("--z0", 0.70)
Z1 = opt("--z1", 0.80)

bpy.ops.wm.open_mainfile(filepath=IN)
arm = next(o for o in bpy.data.objects
            if o.type == "ARMATURE" and any(b.name.startswith("DEF-") for b in o.data.bones))
mesh = max((o for o in bpy.data.objects if o.type == "MESH"
            and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)),
           key=lambda o: len(o.data.vertices))
print("RIG", arm.name, "MESH", mesh.name)

# 躯干中线：spine 链各骨的 head x 取中位
xs = [arm.pose.bones[b].head.x for b in arm.pose.bones.keys()
      if b.startswith("DEF-spine")]
mid = float(np.median(xs))
print("spine 中线 x =", round(mid, 4), " 链骨数", len(xs))

N = len(mesh.data.vertices)
co = np.empty(N * 3)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
mw = np.array(mesh.matrix_world)
wpos = co @ mw[:3, :3].T + mw[:3, 3]

# 目标带
band = (np.abs(wpos[:, 0] - mid) < XW) & (wpos[:, 2] > Z0) & (wpos[:, 2] < Z1)
print("目标带顶点数", int(band.sum()))

vgroups = {g.index: g.name for g in mesh.vertex_groups}
changed = 0
for v in mesh.data.vertices:
    if not band[v.index]:
        continue
    keep = []
    drop = []
    for g in v.groups:
        nm = vgroups[g.group]
        (keep if nm.startswith("DEF-spine") else drop).append((g.group, g.weight))
    if not drop or not keep:
        continue
    tot = sum(w for _, w in keep)
    if tot <= 1e-6:
        continue
    # 清掉非 spine 的权重，spine 的按比例补到 1
    # （顶点组不能按索引赋值，只能用 vertex_groups 的 remove/add）
    for gi, _ in drop:
        mesh.vertex_groups[gi].remove([v.index])
    for gi, w in keep:
        mesh.vertex_groups[gi].add([v.index], w / tot, 'REPLACE')
    changed += 1
print("改动顶点数", changed)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED", OUT_BLEND)

bpy.ops.object.select_all(action="DESELECT")
for o in [arm, mesh]:
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False,
)
print("EXPORT", OUT_GLB)
