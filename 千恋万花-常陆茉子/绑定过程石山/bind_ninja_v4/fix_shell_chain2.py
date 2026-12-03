# 头发壳链骨挂点修复：父骨 DEF-spine -> DEF-spine.006（头骨），编辑模式改
# 幂等：若已是 DEF- 名则跳过改名；若父骨已是 spine.006 则直接通过
# 用法：blender -b --factory-startup --python 本脚本 -- <stageC.blend>
import sys
from pathlib import Path
import bpy

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 1:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <stageC.blend>')
    sys.exit(2)
bpy.ops.wm.open_mainfile(filepath=args[0])

rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'Ninja' in o.name)
mesh = next(o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) > 1000 and
            any(m.type == 'ARMATURE' for m in o.modifiers))
mb = rig.data

# 0) 幂等改名（上一步已在内存改过但没存盘，重新做一遍以适配当前盘上状态）
pairs = [('shell01_01', 'DEF-shell01_01'), ('shell01_02', 'DEF-shell01_02')]
vg = {g.name: g for g in mesh.vertex_groups}
for old, new in pairs:
    if old in vg:
        vg[old].name = new
        print(f'vg {old} -> {new}')
    if old in mb.bones:
        mb.bones[old].name = new
        print(f'bone {old} -> {new}')

# 1) 编辑模式改父骨
bpy.context.view_layer.objects.active = rig
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = mb.edit_bones
b1 = eb.get('DEF-shell01_01')
head = eb.get('DEF-spine.006')
if b1 and head:
    print(f"before: parent={b1.parent.name if b1.parent else None}")
    b1.parent = head
    b1.use_connect = False
    # 重设挂点位置：保持 rest 形态不变（挂点移动不改 rest，只改运动驱动源）
    print(f"after:  parent={b1.parent.name}")
bpy.ops.object.mode_set(mode='OBJECT')

bpy.ops.wm.save_mainfile()
print('PARENT FIXED + SAVED')
