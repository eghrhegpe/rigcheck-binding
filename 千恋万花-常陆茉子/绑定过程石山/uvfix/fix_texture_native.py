# 串色修复 fix2：原生 4096 栅格化（fix1 的 1K→kron 上采样在沟槽边界有 ±4px 块状缝）
# 四张 PBR 同掩码同索引；岛内像素仍不动（只填沟槽）。
# 用法: python fix_texture_native.py <obj> <贴图目录/stem前缀> <outdir> [stem]
import os, sys, json
import numpy as np
from PIL import Image
from scipy import ndimage

OBJ, DIRP, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]
STEM = sys.argv[4] if len(sys.argv) > 4 else None
R = 4096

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

gutter = own == -1
print(f"gutter px @4096(native): {int(gutter.sum())} ({gutter.sum()/own.size*100:.1f}%)")
idx = ndimage.distance_transform_edt(gutter, return_distances=False, return_indices=True)
yy_n, xx_n = idx[0], idx[1]

os.makedirs(OUTDIR, exist_ok=True)
MAPS = ["basecolor", "normal", "roughness", "metallic"]
report = {}
for name in MAPS:
    if STEM:
        src = os.path.join(DIRP, f"{STEM}_{name}.jpg")
    else:
        src = os.path.join(DIRP, [f for f in sorted(os.listdir(DIRP)) if f.endswith(f"_{name}.jpg")][0])
    tex = np.asarray(Image.open(src).convert("RGB"), dtype=np.uint8)
    assert tex.shape[0] == R, tex.shape
    fixed = tex.copy()
    fixed[gutter] = tex[yy_n[gutter], xx_n[gutter]]
    out = os.path.join(OUTDIR, f"fix2_{name}.jpg")
    Image.fromarray(fixed).save(out, quality=95)
    diff = int((fixed != tex).any(axis=2).sum())
    report[name] = {"src": os.path.basename(src), "out": out, "px_changed": diff}
    print(f"{name}: gutter filled {diff} px -> {out}")

json.dump(report, open(os.path.join(OUTDIR, "fix2_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)