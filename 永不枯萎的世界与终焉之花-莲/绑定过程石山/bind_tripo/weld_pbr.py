"""莲 常服主线 PBR 权威源（48,273 面）焊接清理：导入 OBJ → 删松散 → 0.1mm 合并 → 重算法线 → 出件。

与同目录 `weld_clean.py` 的区别：那份给旧线用、输入名写死；这份吃命令行参数，
只服务 `生成源（tripo3d-p2）/贴图生成（2Kpbr）/莲-水手服-v1-2kpbr.obj`。

用法（cwd 主仓根）：
    blender -b --factory-startup --python 永不枯萎的世界与终焉之花-莲/.work/bind_tripo/weld_pbr.py -- \
        <输入 obj> <输出目录>
"""
import sys, os, bpy

argv = sys.argv[sys.argv.index('--') + 1:]
src, outdir = argv[0], argv[1]
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print("WELD|in objects=%d verts=%d faces=%d mats=%d" % (
    len(meshes),
    sum(len(m.data.vertices) for m in meshes),
    sum(len(m.data.polygons) for m in meshes),
    sum(len(m.data.materials) for m in meshes)))

bpy.ops.object.select_all(action='DESELECT')
for m in meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()

me = bpy.context.active_object
me.name = "LianSailorPBR"
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.material_slot_remove_unused()

print("WELD|after verts=%d faces=%d mats=%d" % (
    len(me.data.vertices), len(me.data.polygons), len(me.data.materials)))

stem = os.path.splitext(os.path.basename(src))[0]
obj_out = os.path.join(outdir, stem + "_welded.obj")
blend_out = os.path.join(outdir, stem + "_welded.blend")
bpy.ops.wm.obj_export(filepath=obj_out, export_materials=True)
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print("WELD|out", obj_out)
print("WELD|out", blend_out)
