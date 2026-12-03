"""丛雨 v3 展 UV（Smart UV Project）+ 基础材质槽（2026-11-28）
抄 朝武芳乃/.work/uv_unwrap.py。已绑资产规矩：**只加 UV 层与材质槽，不动拓扑、不动权重**。
输入 绑定成品/congyu_animated.blend（交付版，含 idle/walk），输出 .work/congyu_tex_uv.blend。
用法: blender -b <blend> --python uv_unwrap_congyu.py -- --out <blend>
"""
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = argv[argv.index("--out") + 1] if "--out" in argv else None

ob = bpy.data.objects["congyu_body"]
me = ob.data
bpy.context.view_layer.objects.active = ob
assert not me.uv_layers, "already has UV"

# 清掉 VAST 占位灰材质，留空槽
me.materials.clear()

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")

mat = bpy.data.materials.new(name="congyu_base")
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
