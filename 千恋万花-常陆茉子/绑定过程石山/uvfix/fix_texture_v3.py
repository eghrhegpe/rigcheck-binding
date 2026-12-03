# 串色修复 fix3：按岛核心色补边 + 沟槽外扩
# 动机（split 测试证据）：肤色几何面上仍有褐色纹 → 贴图串色落在皮肤岛边界；
# fix1/fix2 用「最近岛像素」填沟槽，在肤色岛紧邻毛岛处仍吸到毛发色。
# 做法：每岛取核心（离边 >BAND）均色，把该岛边界 BAND 像素内抹成核心色，再按最近邻填沟槽。
# 只对「核心是肤色」的岛补边（R>170 & R>G>B），其它岛（发/眼/衣）原样，避免破坏发丝/眼线细节。
# 用法: python fix_texture_v3.py <obj> <贴图目录/stem> <outdir> [stem] [BAND]
import os, sys, json
import numpy as np
from PIL import Image
from scipy import ndimage

OBJ, DIRP, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]
STEM = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "-" else None
BAND = int(sys.argv[5]) if len(sys.argv) > 5 else 3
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

island = own >= 0
gutter = ~island
# 岛内到边界距离（单次全局 EDT）
dist_in = ndimage.distance_transform_edt(island)
border = island & (dist_in <= BAND)
core = island & (dist_in > BAND)

# 沟槽最近邻索引（用最终 tex 前算一次）
idx = ndimage.distance_transform_edt(gutter, return_distances=False, return_indices=True)
yy_n, xx_n = idx[0], idx[1]

os.makedirs(OUTDIR, exist_ok=True)
MAPS = ["basecolor", "normal", "roughness", "metallic"]
report = {"band": BAND, "maps": {}}

# 先处理 basecolor 决定「哪些岛是肤色」（仅 basecolor 补边）
def load(name):
    if STEM: src = os.path.join(DIRP, f"{STEM}_{name}.jpg")
    else: src = os.path.join(DIRP, [f for f in sorted(os.listdir(DIRP)) if f.endswith(f"_{name}.jpg")][0])
    return np.asarray(Image.open(src).convert("RGB"), dtype=np.uint8), src

bc, bc_src = load("basecolor")
# 每岛核心均色（用 float 累加避免溢出）
idf = own.astype(np.int64).copy(); idf[gutter] = -1
flat_id = idf.ravel(); core_flat = core.ravel()
N = len(roots)
skin_ok = np.zeros(N, bool)
core_mean = {}
for ch in range(3):
    chf = bc[:, :, ch].astype(np.float64)
    s = np.bincount(flat_id[core_flat], weights=chf.ravel()[core_flat], minlength=N)
    c = np.bincount(flat_id[core_flat], minlength=N).astype(np.float64)
    core_mean[ch] = np.where(c > 50, s / np.maximum(c, 1), -1)
# 肤色岛判定（核心均色）
cm_r, cm_g, cm_b = core_mean[0], core_mean[1], core_mean[2]
skin_ok = (cm_r > 170) & (cm_g > 0) & (cm_r >= cm_g) & (cm_g >= cm_b) & (cm_b < 222) & (cm_r <= 255)
print(f"islands={N} skin_islands={int(skin_ok.sum())} border_px={int(border.sum())}")

def process(name):
    tex, src = load(name)
    out = tex.copy().astype(np.float64)
    # 对每个 map 重算该图的核心均色（normal/rough/metal 各自）
    cmap = {}
    for ch in range(3):
        chf = tex[:, :, ch].astype(np.float64)
        s = np.bincount(flat_id[core_flat], weights=chf.ravel()[core_flat], minlength=N)
        c = np.bincount(flat_id[core_flat], minlength=N).astype(np.float64)
        cmap[ch] = np.where(c > 50, s / np.maximum(c, 1), 0)
    # 只对肤色岛的边界像素抹核心色（其它 map 跟随同一 skin_ok 岛集，保证通道对齐）
    apply_mask = border & skin_ok[own]
    ids_apply = flat_id[apply_mask.ravel()]
    for ch in range(3):
        out[:, :, ch][apply_mask] = cmap[ch][ids_apply]
    fixed = np.clip(out, 0, 255).astype(np.uint8)
    # 沟槽外扩（基于已补边的图）
    fixed[gutter] = fixed[yy_n[gutter], xx_n[gutter]]
    dst = os.path.join(OUTDIR, f"fix3_{name}.jpg")
    Image.fromarray(fixed).save(dst, quality=95)
    d = int((fixed != tex).any(axis=2).sum())
    report["maps"][name] = {"src": os.path.basename(src), "out": os.path.basename(dst),
                            "border_inpaint_px": int(apply_mask.sum()), "total_changed_px": d}
    print(f"{name}: border_inpaint={int(apply_mask.sum())} total_changed={d} -> {dst}")

for m in MAPS: process(m)
json.dump(report, open(os.path.join(OUTDIR, "fix3_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)