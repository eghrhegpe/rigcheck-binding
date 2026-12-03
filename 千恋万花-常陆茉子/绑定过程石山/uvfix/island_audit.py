# 全脸/头区串色审计：栅格化每个 UV 岛的贴图颜色，找「皮肤+毛发色混合」的岛
# （单岛脸贴图诊断只覆盖 island 164；可见棕纹在其他岛上，故做全岛统计）
# 用法: python island_audit.py <obj> <basecolor.jpg> <outdir>
import json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image

OBJ, TEX, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]
R = 2048  # 审计分辨率（1/2），够定位混合岛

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

# 3D z 带（岛覆盖顶点的 z 均值）
t2vz = defaultdict(list)
for f in faces:
    for vi, ti in f: t2vz[ti].append(v[vi][2])
zs = [c[2] for c in v]; zmin, zmax = min(zs), max(zs); H = zmax - zmin or 1
vt_root = [find(t) for t in range(len(vt))]
root_z = defaultdict(list)
for ti in range(len(vt)):
    if t2vz[ti]:
        root_z[vt_root[ti]].append(sum(t2vz[ti])/len(t2vz[ti]))

R_ = img[:, :, 0]; G_ = img[:, :, 1]; B_ = img[:, :, 2]
skin = (R_ > 170) & (R_ > G_) & (G_ >= B_) & (B_ < 215)
hair = (R_ > 25) & (R_ < 160) & (R_ >= G_) & (G_ >= B_) & ((R_ - B_) > 18)

report = []
for i in range(N):
    m = own == i
    n = int(m.sum())
    if n < 100: continue
    s = int((m & skin).sum()); h = int((m & hair).sum())
    root = roots[i]
    zc = (sum(root_z.get(root, [0]))/max(1, len(root_z.get(root, [0]))))
    zb = (zc - zmin)/H if H else 0
    mean = img[m].mean(axis=0)
    report.append({"id": i, "px": n, "z_band": round(zb, 3),
                   "skin_pct": round(s/n*100, 1), "hair_pct": round(h/n*100, 1),
                   "mean_rgb": [round(float(c)) for c in mean]})

mixed = [r for r in report if r["skin_pct"] > 5 and r["hair_pct"] > 5]
mixed.sort(key=lambda r: -(r["skin_pct"]+r["hair_pct"]))
os.makedirs(OUTDIR, exist_ok=True)
json.dump({"n_islands": N, "n_sampled": len(report), "mixed_skin_hair": mixed,
           "head_mixed": [r for r in mixed if r["z_band"] > 0.70]},
          open(os.path.join(OUTDIR, "island_audit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 混合岛遮罩可视化（红=皮肤 蓝=毛发 黄=混合岛）
vis = img.astype(np.uint8).copy()
mask_mixed = np.zeros((R, R), bool)
for r in mixed:
    mask_mixed |= (own == r["id"])
vis[mask_mixed & skin] = [255, 0, 0]
vis[mask_mixed & hair] = [0, 0, 255]
Image.fromarray(vis).save(os.path.join(OUTDIR, "mixed_map.png"))

print(f"islands={N} sampled={len(report)} mixed(skin&hair)={len(mixed)} head_mixed={sum(1 for r in mixed if r['z_band']>0.7)}")
for r in mixed[:15]:
    print(f"  id={r['id']:>4} px={r['px']:>7} z={r['z_band']:.2f} skin={r['skin_pct']:>5}% hair={r['hair_pct']:>5}% rgb={r['mean_rgb']}")