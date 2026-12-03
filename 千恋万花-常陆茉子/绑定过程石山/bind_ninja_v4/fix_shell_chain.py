# 头发壳骨链修复：DEF- 前缀（GLB 交付腿/形变探针只认 DEF-*，docs/601）+ 挂点改头骨 + 验证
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

OLD = ['shell01_01', 'shell01_02']
NEW = ['DEF-shell01_01', 'DEF-shell01_02']

for nm in OLD:
    b = mb.bones.get(nm)
    if b is None:
        print('MISS bone', nm); continue
    print(f'{nm}: head={tuple(round(v,3) for v in b.head_local)} '
          f'tail={tuple(round(v,3) for v in b.tail_local)} deform={b.use_deform} '
          f'parent={b.parent.name if b.parent else None}')

# 1) 顶点组改名（glTF 按组名匹配骨名，先改组名，再改骨名，两边同步）
vg = {g.name: g for g in mesh.vertex_groups}
for old, new in zip(OLD, NEW):
    if old in vg:
        vg[old].name = new
        print(f'vg {old} -> {new}')
# 2) 骨改名
for old, new in zip(OLD, NEW):
    b = mb.bones.get(old)
    if b:
        b.name = new
        print(f'bone {old} -> {new}')
# 3) 挂点改头骨（DEF-spine.006 = 颈头链尾），挂点更贴头发根
b1 = mb.bones.get('DEF-shell01_01')
head = mb.bones.get('DEF-spine.006')
if b1 and head:
    oldp = b1.parent.name if b1.parent else None
    b1.parent = head
    b1.use_connect = False
    print(f'parent {oldp} -> DEF-spine.006 (use_connect=False)')

bpy.ops.wm.save_mainfile()
print('FIXED + SAVED')
