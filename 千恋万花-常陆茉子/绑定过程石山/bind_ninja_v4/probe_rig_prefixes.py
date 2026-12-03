# 看主线 rigged blend 里有没有 metarig / 控制骨（决定重摆位路线）
import sys
from pathlib import Path
import bpy

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 1:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <blend>')
    sys.exit(2)
bpy.ops.wm.open_mainfile(filepath=args[0])

for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        bones = o.data.bones
        pref = {}
        for b in bones:
            p = b.name.split('.')[0] if '.' in b.name else b.name
            p = p.split('-')[0] if '-' in p else p
            pref[p] = pref.get(p, 0) + 1
        print(f"ARM {o.name}: total={len(bones)}")
        print(f"  前缀分布: {dict(sorted(pref.items(), key=lambda x: -x[1])[:30])}")
        meta = [b.name for b in bones if 'metarig' in b.name.lower() or 'spine' in b.name.lower() and 'DEF-' not in b.name]
        ctrl_top = [b.name for b in bones if b.parent is None][:15]
        print(f"  根骨: {ctrl_top}")
