"""导出贴图工具用 OBJ：素模（无骨架影响）+ 四边面 + 无贴图（剥掉 v2 底色）
OBJ 是贴图/分件工具的干净输入：不嵌贴图、保四边面、格式简单。
"""
import bpy
ob = bpy.data.objects['fangnai_v1_fixed']
bpy.context.view_layer.objects.active = ob
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
# 临时剥贴图：材质 Base Color 清空成纯白（素模）
for slot in ob.material_slots:
    m = slot.material
    if m and m.use_nodes:
        for n in list(m.node_tree.nodes):
            if n.type == 'TEX_IMAGE':
                m.node_tree.nodes.remove(n)
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Base Color'].default_value = (1, 1, 1, 1)
bpy.ops.wm.obj_export(filepath='fangnai_plain.obj', export_selected_objects=True,
                      export_materials=False, export_uv=True,
                      forward_axis='NEGATIVE_Z', up_axis='Y')
print("EXPORTED fangnai_plain.obj")
