# stageC GLB 导出（与 tripo_stageb 同参：def_bones + 贴图内嵌 + 无动画）
# 用法：blender -b --factory-startup --python 本脚本 -- <stageC.blend> <out.glb>
import sys
from pathlib import Path
import bpy

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <blend> <glb>')
    sys.exit(2)
bpy.ops.wm.open_mainfile(filepath=args[0])

rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'Ninja' in o.name)
mesh = next(o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) > 1000 and
            any(m.type == 'ARMATURE' for m in o.modifiers))
# 清 pose（导出 rest）
for pb in rig.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

nb = len(rig.data.bones)
ndef = sum(1 for b in rig.data.bones if b.use_deform)
nvg = len(mesh.vertex_groups)
cov = sum(1 for v in mesh.data.vertices if any(g.weight > 0 for g in v.groups))
print(f'rig={rig.name} bones={nb} deform={ndef} vgroups={nvg} verts={len(mesh.data.vertices)} covered={cov}')
print('shell bones:', [b.name for b in rig.data.bones if 'shell' in b.name])

bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(
    filepath=args[1], export_format='GLB', use_selection=True,
    export_def_bones=True, export_apply=False, export_animations=False,
    export_skins=True, export_yup=True)
print('EXPORTED', args[1])
