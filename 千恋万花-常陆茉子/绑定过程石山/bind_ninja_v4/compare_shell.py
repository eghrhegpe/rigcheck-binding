# 比对：手工 fix 的 stageC vs 工具直出的 stageC2
# 逐项比：DEF-shell* 骨的 head/tail/parent + 头发壳顶点的权重向量（按组名映射）
# 用法：blender -b --factory-startup --python 本脚本 -- <A.blend> <B.blend>
import sys, json
from pathlib import Path
import bpy
import numpy as np

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <A.blend> <B.blend>')
    sys.exit(2)


def load(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    mesh = max((o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(("WGT-", "VIS-"))),
               key=lambda o: len(o.data.vertices))
    ref = next((m.object for m in mesh.modifiers if m.type == 'ARMATURE' and m.object), None)
    arm = ref or max((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: len(o.data.bones))
    bones = {}
    for b in arm.data.bones:
        if 'shell' in b.name.lower():
            bones[b.name] = dict(
                head=[round(v, 6) for v in b.head_local],
                tail=[round(v, 6) for v in b.tail_local],
                parent=b.parent.name if b.parent else None,
                use_deform=b.use_deform,
                use_connect=b.use_connect,
            )
    # 头发壳顶点 = 权重含 DEF-shell* 的顶点；权重向量按 (组名) 归一到固定序
    vg_names = [g.name for g in mesh.vertex_groups]
    shell_gid = {i for i, nm in enumerate(vg_names) if 'shell' in nm.lower()}
    hair = []
    wvec = {}
    for v in mesh.data.vertices:
        w = {vg_names[g.group]: round(g.weight, 6) for g in v.groups if g.group in shell_gid and g.weight > 1e-6}
        if w:
            hair.append(v.index)
            wvec[v.index] = w
    return dict(path=path, arm=arm.name, mesh=mesh.name, nverts=len(mesh.data.vertices),
                bones=bones, hair=sorted(hair), wvec=wvec)


A = load(args[0])
B = load(args[1])
print('\n=== A ===', json.dumps({k: v for k, v in A.items() if k not in ('hair', 'wvec')}, ensure_ascii=False))
print('=== B ===', json.dumps({k: v for k, v in B.items() if k not in ('hair', 'wvec')}, ensure_ascii=False))

# 骨结构比对
print('\n--- 骨结构 ---')
print('A bones:', sorted(A['bones']))
print('B bones:', sorted(B['bones']))
for nm in sorted(set(A['bones']) | set(B['bones'])):
    a = A['bones'].get(nm); b = B['bones'].get(nm)
    if a and b:
        same = all(a[k] == b[k] for k in ('head', 'tail', 'parent', 'use_deform', 'use_connect'))
        print(f'  {nm}: {"SAME" if same else "DIFF"}')
        if not same:
            print(f'    A={a}')
            print(f'    B={b}')
    else:
        print(f'  {nm}: MISSING A={a is not None} B={b is not None}')

# 头发壳顶点集 + 权重比对
ha, hb = set(A['hair']), set(B['hair'])
print('\n--- 头发壳 ---')
print(f'  A verts={len(ha)}  B verts={len(hb)}  同集={ha == hb}  A-B={len(ha - hb)}  B-A={len(hb - ha)}')
common = ha & hb
diffs = []
for i in common:
    wa = A['wvec'][i]; wb = B['wvec'][i]
    keys = set(wa) | set(wb)
    d = max(abs(wa.get(k, 0.0) - wb.get(k, 0.0)) for k in keys)
    if d > 1e-4:
        diffs.append((i, d, wa, wb))
print(f'  权重向量差异 >1e-4 的顶点: {len(diffs)}/{len(common)}')
if diffs:
    diffs.sort(key=lambda x: -x[1])
    for i, d, wa, wb in diffs[:8]:
        print(f'    v{i} maxdiff={d:.6f} A={wa} B={wb}')

print('\nRESULT:', 'EQUIVALENT' if (set(A['bones']) == set(B['bones']) and ha == hb and not diffs) else 'DIFFERENT')
