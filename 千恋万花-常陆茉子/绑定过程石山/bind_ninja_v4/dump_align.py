# 导出两代件顶点云（.work 中间件，不进 git）：
#   校服 Body（matsuri_tripo_rigged.blend）→ 常陆茉子-校服-body_pts.psv
#   忍者 Ninja_v4_Body（ninja_v4_stageA.blend）→ 常陆茉子-忍者-ninja_pts.psv
# 用途：numpy 侧跑相似变换 ICP 求 s·R·x+t（stageA 对齐用）
import sys, os
from pathlib import Path
import bpy

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 4:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <校服.blend> <忍者.blend> <out1.psv> <out2.psv>')
    sys.exit(2)
school_blend, ninja_blend, out1, out2 = args

def dump(path, obj_name, out_psv):
    bpy.ops.wm.open_mainfile(filepath=path)
    o = bpy.data.objects[obj_name]
    mw = o.matrix_world
    n = len(o.data.vertices)
    with open(out_psv, 'w') as f:
        f.write(f'# {path} {obj_name} n={n}\n')
        import array
        for v in o.data.vertices:
            p = mw @ v.co
            f.write(f'{p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n')
    print(f'[dump] {obj_name} {n} -> {out_psv}')

dump(school_blend, 'Body', out1)
dump(ninja_blend, 'Ninja_v4_Body', out2)
print('DUMP_DONE')
