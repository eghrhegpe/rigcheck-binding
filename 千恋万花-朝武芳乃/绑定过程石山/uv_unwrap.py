"""智能展 UV（Smart UV Project）+ 建基础材质槽（2026-11-28）

已绑资产：只加 UV 层与材质槽，不动拓扑、不动权重（不触发重刷规矩）。
Smart UV 角度限 66°（默认）+ 岛间距足够，适合后续整图烘焙/手绘。
用法：
  blender -b fangnai_rigged_fixed.blend --python uv_unwrap.py -- --out fangnai_rigged_uv.blend
"""
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = argv[argv.index("--out") + 1] if "--out" in argv else None

ob = bpy.data.objects["fangnai_v1_fixed"]
me = ob.data
bpy.context.view_layer.objects.active = ob
assert not me.uv_layers, "already has UV"

# 清掉占位灰材质（VAST Kd 0.8），留空槽
me.materials.clear()

# Smart UV Project
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")

# 基础材质槽（无贴图，等画）
mat = bpy.data.materials.new(name="fangnai_base")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
me.materials.append(mat)
me.polygons.foreach_set("material_index", [0] * len(me.polygons))

uv = me.uv_layers[0]
print("UV layer:", uv.name, "faces:", len(me.polygons))
print("MATERIALS:", len(me.materials), me.materials[0].name)

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("saved →", out_path)
