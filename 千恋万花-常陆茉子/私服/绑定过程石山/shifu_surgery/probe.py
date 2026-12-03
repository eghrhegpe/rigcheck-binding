"""v4 背板探针：定板/袖/臂/背布的几何事实，为剥离手术定判据（2026-12-02）
只读不写。模型面朝 +X（背 = -X 侧），手臂沿 z 轴伸展（T-pose）。
"""
import sys
from collections import defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else '千恋万花-常陆茉子/私服/生成源（tripo3d-p2）/智能网格/常陆茉子-私服-v4.obj'
vs = []; quads = []
for line in open(path, encoding='utf-8', errors='ignore'):
    if line.startswith('v '):
        p = line.split(); vs.append((float(p[1]), float(p[2]), float(p[3])))
    elif line.startswith('f '):
        idx = [int(t.split('/')[0]) - 1 for t in line.split()[1:]]
        quads.append(idx)

parent = list(range(len(vs)))
def find(a):
    while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
for idx in quads:
    for i in idx[1:]: union(idx[0], i)
comp_verts = defaultdict(list)
for i in range(len(vs)): comp_verts[find(i)].append(i)
big = max(comp_verts, key=lambda r: len(comp_verts[r]))
print('最大件 root', big, len(comp_verts[big]), '顶点')

def fcenter(idx):
    n = len(idx)
    return (sum(vs[i][0] for i in idx) / n, sum(vs[i][1] for i in idx) / n, sum(vs[i][2] for i in idx) / n)

big_faces = [idx for idx in quads if find(idx[0]) == big]
print('最大件面(quad):', len(big_faces))

def hist(faces, sel, axis=0, step=0.015, label=''):
    h = defaultdict(int)
    for idx in faces:
        cx, cy, cz = fcenter(idx)
        if sel(cx, cy, cz):
            v = (cx, cy, cz)[axis]
            h[round(v / step) * step] += 1
    print(label)
    for k in sorted(h): print(f'   {k:+.3f}: {h[k]}')

# A: 桥带区(|z| .12-.28, y .55-.80) 面 cx 分布 —— 板/臂/垂袖布在此带的 x 分层
hist(big_faces, lambda cx, cy, cz: 0.55 < cy < 0.80 and 0.12 < abs(cz) < 0.28,
     axis=0, step=0.012, label='A 桥带面 cx 分布 (y.55-.80 |z|.12-.28):')
# B: 中央背区(|z|<0.10, y .55-.80) 面 cx 分布 —— 背布/板在此是否分层
hist(big_faces, lambda cx, cy, cz: 0.55 < cy < 0.80 and abs(cz) < 0.10,
     axis=0, step=0.012, label='B 中央背区面 cx 分布 (|z|<0.10):')
# C: 臂管截面: |z|>0.15 且 y>0.70 的顶点 y/x 分布
h = defaultdict(int)
for i in comp_verts[big]:
    x, y, z = vs[i]
    if abs(z) > 0.15 and y > 0.70: h[round(y / 0.02) * 0.02] += 1
print('C 臂区顶点 y 分布 (|z|>0.15, y>0.70):')
for k in sorted(h): print(f'   {k:.3f}: {h[k]}')
h = defaultdict(int)
for i in comp_verts[big]:
    x, y, z = vs[i]
    if abs(z) > 0.15 and y > 0.70: h[round(x / 0.012) * 0.012] += 1
print('C2 臂区顶点 x 分布:')
for k in sorted(h): print(f'   {k:+.3f}: {h[k]}')
# D: 垂袖布(悬在臂下): |z|>0.15, y<0.70 顶点范围
pts = [vs[i] for i in comp_verts[big] if abs(vs[i][2]) > 0.15 and vs[i][1] < 0.70]
if pts:
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [abs(p[2]) for p in pts]
    print(f'D 垂袖布顶点 {len(pts)} x[{min(xs):+.3f},{max(xs):+.3f}] y[{min(ys):.3f},{max(ys):.3f}] |z|[{min(zs):.3f},{max(zs):.3f}]')
# E: 背侧桥带面 y 分布（cx<-0.02 只看背侧）—— 板的 y 上下界
h = defaultdict(int)
for idx in big_faces:
    cx, cy, cz = fcenter(idx)
    if 0.12 < abs(cz) < 0.30 and cx < -0.02: h[round(cy / 0.02) * 0.02] += 1
print('E 背侧桥带面(|z|.12-.30, cx<-0.02) y 分布:')
for k in sorted(h): print(f'   {k:.3f}: {h[k]}')
# F: 同带前侧(cx>-0.02)面数对照
n_front = sum(1 for idx in big_faces if (lambda c: 0.12 < abs(c[2]) < 0.30 and c[0] > -0.02 and 0.55 < c[1] < 0.80)(fcenter(idx)))
print('F 对照: 同带前侧(cx>-0.02)面数 =', n_front)
