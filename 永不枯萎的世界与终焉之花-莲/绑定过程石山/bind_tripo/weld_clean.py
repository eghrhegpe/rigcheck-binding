"""莲 tri 件焊接清理: 导入已校正 OBJ → 删零面积面/薄片 → 0.1mm 焊接 → 重算法线 → 出 OBJ/blend"""
import sys, bpy, json
from mathutils import Vector
W = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=W+"/lian_nomesh_rig.obj")
mesh=[o for o in bpy.data.objects if o.type=='MESH']
print("WELD|in objects=%d verts=%d faces=%d"%(
    len(mesh), sum(len(m.data.vertices) for m in mesh), sum(len(m.data.polygons) for m in mesh)))
bpy.ops.object.select_all(action='DESELECT')
for m in mesh: m.select_set(True)
bpy.context.view_layer.objects.active = mesh[0]
# 1) join 成单一对象 (保留材质槽)
bpy.ops.object.join()
me = bpy.context.active_object
me.name = "LianBody"
# 2) 删零面积面 + 自由边孤立面
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)   # 0.1mm
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
v=len(me.data.vertices); f=len(me.data.polygons)
print("WELD|after weld verts=%d faces=%d"%(v,f))
# 3) 材质清理: 只留用到的
bpy.ops.object.material_slot_remove_unused()
print("WELD|materials=%d"%len(me.data.materials))
bpy.ops.wm.obj_export(filepath=W+"/lian_welded.obj", export_materials=True)
bpy.ops.wm.save_as_mainfile(filepath=W+"/lian_welded.blend")
print("WELD|exported")
