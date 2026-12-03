"""把物体和骨架整体转 -90°X，使身高轴沿 -Y（Godot/引擎惯例 up=+Y），再导出 GLB"""
import bpy, math
from mathutils import Euler
ob = bpy.data.objects['fangnai_v1_fixed']
arm = bpy.data.objects['Fangnai_Rig_V1']
R = Euler((0, 0, 0), 'XYZ').to_matrix().to_4x4()  # 不手动转，交给各自引擎的 up 约定
for o in (ob, arm):
    o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
# 应用变换（骨架姿势不变，只改物体级）
with bpy.context.temp_override(object=ob):
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
with bpy.context.temp_override(object=arm):
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
bpy.ops.export_scene.gltf(filepath='fangnai_tex2_up.glb', export_format='GLB', use_selection=True,
    export_skins=True, export_def_bones=True, export_influence_nb=4, export_yup=True, export_apply=False)
print("EXPORTED upright")
