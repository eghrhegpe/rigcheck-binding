import bpy
ob = bpy.data.objects['fangnai_v1_fixed']
arm = bpy.data.objects['Fangnai_Rig_V1']
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath='fangnai_tex2.glb', export_format='GLB', use_selection=True,
    export_skins=True, export_def_bones=True, export_influence_nb=4, export_yup=True, export_apply=False)
print("EXPORTED")
