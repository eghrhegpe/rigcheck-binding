# 串色类型诊断：脸岛内像素按「离岛边距离」分层，统计各层的颜色偏离（非肤色像素占比）
# - 边缘层偏离高、内层干净 → 边缘采样渗色 → 岛色外扩（padding dilation）可修
# - 内层也脏 → 岛被邻岛盖写（ghost）→ 本地不可修，回生成端
# 用法: python bleed_diag.py <obj> <basecolor.jpg> <outdir>
import json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image
from scipy import ndimage  # 距离变换

OBJ, TEX, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]
R = 1024

vt, v, faces = [], [], []
for ln in open(OBJ, "r", encoding="utf-8", errors="replace"):
    p = ln.split()
    if not p: continue
    if p[0] == "v": v.append(tuple(float(x) for x in p[1:4]))
    elif p[0] == "vt": vt.append((float(p[1]), float(p[2])))
    elif p[0] == "f":
        f = []
        for tok in p[1:]:
            a = tok.split("/")
            vi, ti = int(a[0]), (int(a[1]) if len(a) > 1 and a[1] else 0)
            f.append((vi-1 if vi > 0 else len(v)+vi, ti-1 if ti > 0 else len(vt)+ti))
        faces.append(f)

parent = list(range(len(vt)))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
for f in faces:
    ts = [ti for _, ti in f]
    for k in range(1, len(ts)):
        union(ts[0], ts[k])
roots = sorted(set(find(t) for t in range(len(vt))))
rid = {r: i for i, r in enumerate(roots)}
N = len(roots)

own = np.full((R, R), -1, dtype=np.int32)
def px(p): return (int(p[0]*R), int((1.0-p[1])*R))
def edge_fn(a, b, p): return (p[0]-a[0])*(b[1]-a[1]) - (p[1]-a[1])*(b[0]-a[0])
for f in faces:
    ts = [vt[ti] for _, ti in f]
    if len(ts) < 3: continue
    isl = rid[find(f[0][1])]
    pts = [px(t) for t in ts]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x1 = max(0, min(xs)), min(R-1, max(xs)); y0, y1 = max(0, min(ys)), min(R-1, max(ys))
    if x1 < x0 or y1 < y0: continue
    a, b, c = pts[0], pts[1], pts[2]
    area = edge_fn(a, b, c)
    if area == 0: continue
    yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
    m = (edge_fn(b,c,(xx,yy))/area >= 0) & (edge_fn(c,a,(xx,yy))/area >= 0) & (edge_fn(a,b,(xx,yy))/area >= 0)
    sub = own[y0:y1+1, x0:x1+1]
    sub[m & (sub == -1)] = isl

img = np.asarray(Image.open(TEX).convert("RGB").resize((R, R), Image.BILINEAR), dtype=np.float32)

# 脸岛 = 岛 164（island_mask.py 已定位）；复算防御：肤色+z 头区最大岛
t2vz = defaultdict(list)
for f in faces:
    for vi, ti in f: t2vz[ti].append(v[vi][2])
zs = [c[2] for c in v]; zmin, zmax = min(zs), max(zs); H = zmax-zmin or 1
cand = []
for i in range(N):
    m = own == i
    n = int(m.sum())
    if n < 200: continue
    mean = img[m].mean(axis=0)
    if not (mean[0] > 170 and mean[0] > mean[1] > mean[2] and mean[2] < 215): continue
    r = find(next(t for t in range(len(vt)) if rid[find(t)] == i))
    zc = np.mean([np.mean(t2vz[t]) for t in range(len(vt)) if find(t) == r])
    if (zc - zmin)/H > 0.70:
        cand.append((n, i))
cand.sort(reverse=True)
fid = 164 if 164 < N and (own == 164).sum() > 200 else cand[0][1]

m = own == fid
# 距离变换：岛内每像素到岛边的像素距离（R 栅格；×4 = 4096 像素距）
dist = ndimage.distance_transform_edt(m)
img_isl = img.copy()
# 肤色基准：岛内核（dist >= 20）中位色
core = m & (dist >= 20)
core_rgb = np.median(img[core].reshape(-1, 3), axis=0) if core.sum() > 50 else np.median(img[m].reshape(-1, 3), axis=0)

# 偏离度量：与核中位色的欧氏距离
d = np.linalg.norm(img - core_rgb, axis=2)
DEV = 60.0  # >60 视为脏色（深棕发~(60,40,30) 距肤~200；衣藏青距肤~150）
bands = [(0, 2), (2, 4), (4, 8), (8, 16), (16, 32), (32, 10**9)]
rows = []
for lo, hi in bands:
    bm = m & (dist >= lo) & (dist < hi)
    n = int(bm.sum())
    if n == 0: continue
    dirty = int((d[bm] > DEV).sum())
    rows.append({"band_px": f"{lo}-{hi}", "n": n, "dirty": dirty, "dirty_pct": round(dirty/n*100, 1)})
os.makedirs(OUTDIR, exist_ok=True)
json.dump({"face_island": int(fid), "core_rgb": [round(float(c),1) for c in core_rgb],
           "bands": rows}, open(os.path.join(OUTDIR, "bleed_diag.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("face island:", fid, "core_rgb:", [round(float(c),1) for c in core_rgb])
for r in rows:
    print(f"  dist {r['band_px']:>9} px: n={r['n']:>6} dirty={r['dirty']:>6} ({r['dirty_pct']}%)")
# 脏色像素分布图（红=脏）
dbg = img.copy()
dbg[m & (d > DEV)] = [255, 0, 0]
Image.fromarray(dbg.astype(np.uint8)).save(os.path.join(OUTDIR, "bleed_map.png"))
