# 读 stageC blend：连通壳 × 主导骨分布，判「头发/飘带要不要骨链」
# 用法：blender -b --factory-startup --python 本脚本 -- <stageC.blend> <out.json>
import sys, json
from pathlib import Path
from collections import defaultdict
import bpy
import numpy as np

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <blend> <out.json>')
    sys.exit(2)
blend, out_json = args
bpy.ops.wm.open_mainfile(filepath=blend)

mesh = next(o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(('WGT-', 'VIS-'))
            and len(o.data.vertices) > 1000)
print('[probe] mesh:', mesh.name, 'verts:', len(mesh.data.vertices))
me = mesh.data
n = len(me.vertices)

# 连通壳
parent = list(range(n))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[rb] = ra
for e in me.edges:
    union(e.vertices[0], e.vertices[1])
groups = defaultdict(list)
for i in range(n):
    groups[find(i)].append(i)

gnames = [g.name for g in mesh.vertex_groups]
Wg = np.zeros((n, len(gnames)), dtype=np.float32)
for v in me.vertices:
    for g in v.groups:
        Wg[v.index, g.group] = g.weight
co = np.empty(n * 3, dtype=np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(n, 3)

HOST = ('DEF-thigh', 'DEF-shin', 'DEF-foot', 'DEF-pelvis', 'DEF-spine', 'DEF-breast')
out = []
for root, idxs in groups.items():
    if len(idxs) < 100:
        continue
    p = co[idxs]
    zlo, zhi = float(p[:, 2].min()), float(p[:, 2].max())
    # 主导骨 top6
    cnt = defaultdict(int)
    dom = Wg[idxs].argmax(1)
    for di in dom:
        cnt[gnames[di]] += 1
    top = sorted(cnt.items(), key=lambda x: -x[1])[:6]
    host = [k for k in cnt if k.startswith(HOST)]
    out.append({
        'verts': len(idxs),
        'zlo': round(zlo, 4), 'zhi': round(zhi, 4), 'span': round(zhi - zlo, 4),
        'cx': round(float(p[:, 0].mean()), 4), 'cz': round(float(p[:, 2].mean()), 4),
        'dominant_top6': [[k, v, round(100 * v / len(idxs), 1)] for k, v in top],
        'hostile_bones': sorted(host),
        'hostile_count': len(host),
    })
out.sort(key=lambda s: -s['verts'])
json.dump(out, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'[probe] shells(>=100v)={len(out)} -> {out_json}')
for s in out[:14]:
    d = s['dominant_top6']
    print(f"  #{s['verts']:>5}v z{s['zlo']:.2f}~{s['zhi']:.2f}(span {s['span']:.2f}) cx={s['cx']:+.3f} hostile={s['hostile_count']} "
          f"top={[(x[0], x[2]) for x in d[:4]]}")
