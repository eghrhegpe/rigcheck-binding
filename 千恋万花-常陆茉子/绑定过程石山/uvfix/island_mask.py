# 岛遮罩栅格化 + 皮肤色分类 + 像素级重叠诊断 + 脸岛裁剪
# 用法: python island_mask.py <obj> <basecolor.jpg> <outdir>
# 输出: outdir/{diag.json, face_crop.png, face_mask.png, overlap_mask.png}
import json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image

OBJ, TEX, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]
R = 1024  # 栅格化分辨率（4096 的 1/4，够定位）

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

# 岛 id 稠密化
roots = sorted(set(find(t) for t in range(len(vt))))
rid = {r: i for i, r in enumerate(roots)}
N = len(roots)

# 栅格化：own[py,px] = 岛 id（半像素中心采样，先到先得）+ 冲突计数
own = np.full((R, R), -1, dtype=np.int32)
conflict = np.zeros((R, R), dtype=np.int32)

def px(p):
    return (int(p[0] * R), int((1.0 - p[1]) * R))  # u→x, v 翻转→y

def edge_fn(a, b, p):
    return (p[0]-a[0])*(b[1]-a[1]) - (p[1]-a[1])*(b[0]-a[0])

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
    w0 = edge_fn(b, c, (xx, yy)) / area
    w1 = edge_fn(c, a, (xx, yy)) / area
    w2 = edge_fn(a, b, (xx, yy)) / area
    m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
    sub = own[y0:y1+1, x0:x1+1]
    hit = m & (sub != isl)
    conflict[y0:y1+1, x0:x1+1] += hit
    sub[m & (sub == -1)] = isl
    # 已被别的岛占的像素不覆盖，只记冲突

# 岛平均色（own 遮罩内采样贴图）
img = np.asarray(Image.open(TEX).convert("RGB").resize((R, R), Image.BILINEAR), dtype=np.float32)
islands = []
for i in range(N):
    m = own == i
    n = int(m.sum())
    if n < 4: continue
    mean = img[m].mean(axis=0)
    islands.append({"id": i, "px": n, "rgb": [round(float(c), 1) for c in mean]})

# 3D z 带复用：岛内顶点 z
t2vz = defaultdict(list)
for f in faces:
    for vi, ti in f:
        t2vz[ti].append(v[vi][2])
zs = [c[2] for c in v]; zmin, zmax = min(zs), max(zs); H = zmax - zmin or 1
by_id = {r["id"]: r for r in islands}
for ti in range(len(vt)):
    r = by_id.get(rid[find(ti)])
    if r and "z" not in r:
        r["z"] = round((sum(t2vz[ti])/len(t2vz[ti]) - zmin)/H, 3)

# 皮肤岛 = R>G>B 且 R>170 B<210（肤色偏红暖）且 z 带 >0.7（头区）
skin = [r for r in islands if r["rgb"][0] > 170 and r["rgb"][0] > r["rgb"][1] > r["rgb"][2]
        and r["rgb"][2] < 215 and r.get("z", 0) > 0.70]
skin.sort(key=lambda r: -r["px"])

os.makedirs(OUTDIR, exist_ok=True)
n_conf = int((conflict > 0).sum())
json.dump({"n_islands": N, "n_raster_islands": len(islands),
           "conflict_px_at_R": n_conf, "conflict_ratio": round(n_conf/(R*R), 4),
           "skin_islands": skin[:8], "top_islands": sorted(islands, key=lambda r: -r["px"])[:12]},
          open(os.path.join(OUTDIR, "diag.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 脸岛 = 最大皮肤头区岛 → 裁 4096 原图（岛 bbox 外扩 64px）
tex_full = Image.open(TEX).convert("RGB")
W = tex_full.width
if skin:
    fid = skin[0]["id"]
    m = own == fid
    ys, xs = np.where(m)
    # R 坐标 → 4096 坐标 ×4
    x0, x1 = max(0, xs.min()*4-64), min(W, xs.max()*4+64)
    y0, y1 = max(0, ys.min()*4-64), min(W, ys.max()*4+64)
    tex_full.crop((x0, y0, x1, y1)).save(os.path.join(OUTDIR, "face_crop.png"))
    Image.fromarray(((own == fid)*255).astype(np.uint8)).resize((W, W), Image.NEAREST).crop((x0, y0, x1, y1)).save(os.path.join(OUTDIR, "face_mask.png"))
    Image.fromarray((np.clip(conflict, 0, 1)*255).astype(np.uint8)).save(os.path.join(OUTDIR, "overlap_mask.png"))
    print(f"face island id={fid} px={skin[0]['px']} rgb={skin[0]['rgb']} z={skin[0].get('z')}")
    print(f"crop box 4096: [{x0},{y0},{x1},{y1}]")
print(f"conflict_px@{R}={n_conf} ratio={n_conf/(R*R):.4f}")
