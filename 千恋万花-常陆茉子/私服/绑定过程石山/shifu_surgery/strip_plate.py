"""v4 背板剥离手术 v1（2026-12-02）
删背侧桥帘面：面中心满足
  cx < -0.02            背侧（模型面朝 +X，背 = -X）
  0.12 <= |cz| <= 0.30  两袖之间的桥区（袖端 |z|>0.30 保留，躯干 |z|<0.12 保留）
  0.56 <= cy <= 0.78    帘布主体高度带（探针 E：峰在 y0.66-0.72）
保留：前侧衣身、袖端、手掌（z±0.349 远点 y0.659）、垂袖布、躯干背布。
输出：删面版 OBJ（v/f 不带 vt，手术稿）+ 连通块复检。
"""
import sys
from collections import defaultdict

src = '千恋万花-常陆茉子/私服/生成源（tripo3d-p2）/智能网格/常陆茉子-私服-v4.obj'
dst = '千恋万花-常陆茉子/私服/.work/shifu_surgery/shifu-v4-剥背板.obj'

vs = []; faces = []  # faces = 原始行 token（保留四边面）
for line in open(src, encoding='utf-8', errors='ignore'):
    if line.startswith('v '):
        p = line.split(); vs.append((float(p[1]), float(p[2]), float(p[3])))
    elif line.startswith('f '):
        faces.append(line.split()[1:])

def fcenter(idx):
    pts = [vs[i] for i in idx]
    n = len(pts)
    return (sum(p[0] for p in pts)/n, sum(p[1] for p in pts)/n, sum(p[2] for p in pts)/n)

kept, dropped = [], 0
for idx in faces:
    ids = [int(t.split('/')[0]) - 1 for t in idx]
    cx, cy, cz = fcenter(ids)
    if cx < -0.02 and 0.12 <= abs(cz) <= 0.30 and 0.56 <= cy <= 0.78:
        dropped += 1
        continue
    kept.append(idx)
print(f'删面 {dropped} / 总面 {len(faces)} → 保留 {len(kept)}')

# 连通块复检（顶点级 DSU）
parent = list(range(len(vs)))
def find(a):
    while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
for idx in kept:
    ids = [int(t.split('/')[0]) - 1 for t in idx]
    for i in ids[1:]: union(ids[0], i)
comp = defaultdict(int)
for i in range(len(vs)): comp[find(i)] += 1
sizes = sorted((s for s in comp.values() if s > 20), reverse=True)
print('连通块(>20顶):', sizes[:10])
print('顶点数不变（孤顶不清理，Blender merge by distance 处理）')

with open(dst, 'w', encoding='utf-8') as f:
    f.write('# shifu v4 plate-strip surgery v1 (back curtain removed)\n')
    for i, p in enumerate(vs):
        f.write(f'v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n')
    for idx in kept:
        f.write('f ' + ' '.join(idx) + '\n')
print('写出', dst)
