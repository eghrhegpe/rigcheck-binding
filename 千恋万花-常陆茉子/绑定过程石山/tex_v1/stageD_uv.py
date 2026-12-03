"""stageD_uv.py — matsuri_rigged_v4.blend → Smart UV 展开版（.work/tex_v1/matsuri_tex.blend）

已绑资产纪律：只加 UV 层 + 换材质槽，不动拓扑、不动权重
（芳乃先例 千恋万花-朝武芳乃/.work/uv_unwrap.py，2026-11-28 验证安全）。
v4 的 OBJ 来源件是零 UV（asset.json images=0），必须先展开才能烘。

跑法（cwd = 仓库根）：
  blender -b 千恋万花-常陆茉子/绑定成品/matsuri_rigged_v4.blend \
      --python 千恋万花-常陆茉子/.work/tex_v1/stageD_uv.py -- --out <tex.blend>
"""
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = argv[argv.index("--out") + 1] if "--out" in argv else None

ob = bpy.data.objects["Matsuri_Body"]
me = ob.data
bpy.context.view_layer.objects.active = ob

# 权重快照：UV 操作前后必须逐位一致（防呆，不靠「应该没事」）
def wsum_snapshot():
    n = len(me.vertices)
    tot = np.zeros(n, dtype=np.float64)
    for v in me.vertices:
        for g in v.groups:
            tot[v.index] += g.weight
    return tot

before = wsum_snapshot()
assert not me.uv_layers, "already has UV layers"

# 清掉 OBJ 占位灰材质（VAST），留空槽
me.materials.clear()

# Smart UV Project（芳乃同参数：66° / 岛距 0.02）
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")

mat = bpy.data.materials.new(name="matsuri_base")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
me.materials.append(mat)
me.polygons.foreach_set("material_index", [0] * len(me.polygons))

after = wsum_snapshot()
dmax = float(np.abs(after - before).max()) if len(before) else 0.0
print(f"[uv] layer={me.uv_layers[0].name} faces={len(me.polygons)}")
print(f"[uv] materials={len(me.materials)} {me.materials[0].name}")
print(f"[uv] weight delta max={dmax:.2e}  (must be 0)")
assert dmax == 0.0, "weights changed by UV op!"

# z 直方图（5cm 一档）：给 stageE 配色分区定标
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
zz = co.reshape(-1, 3)[:, 2] * ob.scale.z + ob.location.z
hist, edges = np.histogram(zz, bins=np.arange(0.0, 1.05, 0.05))
print("[z-hist] (bin -> verts)")
for h, e in zip(hist, edges):
    print(f"  {e:.2f}-{e+0.05:.2f}: {h}")

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("[stageD] saved ->", out_path)
