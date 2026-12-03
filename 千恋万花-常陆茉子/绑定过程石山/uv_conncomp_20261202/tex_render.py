"""tex_render.py — 一次性正交贴图渲染器（z-buffer + UV 采样），用来目视判断贴图在模型上的表现。

用法: python -I tex_render.py <obj.obj> <out.png> [--res 900] [--axis x] [--sign +1] [--crop-head]
约定（茉子休闲服 v3 实测）：up=Y，面朝 +X，宽度沿 Z。
"""
import sys, os, json
import numpy as np
from PIL import Image

obj, out = sys.argv[1], sys.argv[2]
argv = sys.argv[3:]
def opt(f, d=None):
    return argv[argv.index(f)+1] if f in argv else d
RES = int(opt("--res", 900))
VIEW = opt("--axis", "x")          # 视角轴（相机沿此轴看）
SGN = int(opt("--sign", 1))        # 相机在 +1 侧
CROP_HEAD = "--crop-head" in argv
FLAT = "--flat" in argv

def parse(path):
    verts, vts, faces = [], [], []
    mtllib = None
    for line in open(path, encoding="utf-8", errors="ignore"):
        if line.startswith("v "):
            p = line.split(); verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("vt "):
            p = line.split(); vts.append((float(p[1]), float(p[2])))
        elif line.startswith("mtllib"):
            mtllib = line.split(None, 1)[1].strip()
        elif line.startswith("f "):
            vi, ti = [], []
            for tok in line.split()[1:]:
                parts = tok.split("/")
                vi.append(int(parts[0])); ti.append(int(parts[1]) if len(parts) > 1 and parts[1] else None)
            faces.append((vi, ti))
    return verts, vts, faces, mtllib

V, VT, F, mtl = parse(obj)
def norm(i, n): return i-1 if i > 0 else n+i

tex_path = None
if mtl:
    base = os.path.join(os.path.dirname(os.path.abspath(obj)), mtl)
    if not os.path.exists(base):
        base = os.path.join(os.path.dirname(os.path.abspath(obj)), os.path.basename(mtl))
    if os.path.exists(base):
        for line in open(base, encoding="utf-8", errors="ignore"):
            if line.lower().startswith("map_kd"):
                cand = os.path.join(os.path.dirname(base), line.split(None, 1)[1].strip())
                if os.path.exists(cand):
                    tex_path = cand
if tex_path is None:
    # 兜底：同目录 *_basecolor.jpg
    d = os.path.dirname(os.path.abspath(obj))
    for f in os.listdir(d):
        if f.endswith((".jpg", ".png")) and "basecolor" in f:
            tex_path = os.path.join(d, f); break
print("texture:", tex_path)
img = Image.open(tex_path).convert("RGB")
TW, TH = img.size
TEX = np.asarray(img).astype(np.float32)

P = np.array(V)
lo, hi = P.min(axis=0), P.max(axis=0)
# 视角：相机沿 axis 从 sign 侧看
ax = {"x": 0, "y": 1, "z": 2}[VIEW]
other = [a for a in range(3) if a != ax]
# up 轴 = y (除非视角是 y)
up_ax = 1 if ax != 1 else 2
right_ax = [a for a in other if a != up_ax][0]

if CROP_HEAD:
    top = hi[1]
    keep = P[:, 1] > top - 0.30 * (hi[1]-lo[1])
    idx = set(np.nonzero(keep)[0].tolist())

cx = 0.5*(lo[right_ax]+hi[right_ax]); cy = 0.5*(lo[up_ax]+hi[up_ax])
if CROP_HEAD:
    cy = hi[1] - 0.15*(hi[1]-lo[1])
    cx = 0.5*(lo[right_ax]+hi[right_ax])
span = max(hi[other]-lo[other]) if not CROP_HEAD else 0.32*(hi[1]-lo[1])
aspect = RES
scale = RES/ (span*1.08)

def to_px(pts):
    u = (pts[:, right_ax]-cx)*scale + RES/2
    v = RES/2 - (pts[:, up_ax]-cy)*scale
    return u, v

depth_buf = np.full((RES, RES), -1e18, dtype=np.float64)
color = np.zeros((RES, RES, 3), dtype=np.float32)
color[:] = 255

tris = []
for vi, ti in F:
    if len(ti) < 3 or any(t is None for t in ti): continue
    if CROP_HEAD and not all((v-1) in idx for v in vi): continue
    pts = [P[norm(v, len(V))-0] for v in vi]
    d = (pts[0][ax]-cx)*SGN  # 深度：越靠近相机越大
    tris.append((vi, ti, pts, d))

tris.sort(key=lambda t: -t[3])  # 远的先画

for vi, ti, pts, d in tris:
    u, v = to_px(np.array(pts))
    if not np.isfinite(u).all(): continue
    uv = np.array([VT[norm(t, len(VT))] for t in ti])
    x0 = max(int(np.floor(u.min())), 0); x1 = min(int(np.ceil(u.max()))+1, RES)
    y0 = max(int(np.floor(v.min())), 0); y1 = min(int(np.ceil(v.max()))+1, RES)
    if x1 <= x0 or y1 <= y0: continue
    xs = np.arange(x0, x1)+0.5; ys = np.arange(y0, y1)+0.5
    X, Y = np.meshgrid(xs, ys)
    # 重心插值
    den = (v[1]-v[2])*(u[0]-u[2]) + (u[2]-u[1])*(v[0]-v[2])
    if abs(den) < 1e-9: continue
    w0 = ((v[1]-v[2])*(X-u[2]) + (u[2]-u[1])*(Y-v[2]))/den
    w1 = ((v[2]-v[0])*(X-u[2]) + (u[0]-u[2])*(Y-v[2]))/den
    w2 = 1-w0-w1
    inside = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
    if not inside.any(): continue
    # 深度插值（用重心对世界坐标做透视无关的正交深度插值即可）
    wz = w0*pts[0][ax] + w1*pts[1][ax] + w2*pts[2][ax]
    cur = depth_buf[y0:y1, x0:x1]
    upd = inside & ((wz*SGN) > cur)
    if not upd.any(): continue
    depth_buf[y0:y1, x0:x1][upd] = (wz*SGN)[upd]
    su = w0*uv[0][0] + w1*uv[1][0] + w2*uv[2][0]
    sv = w0*uv[0][1] + w1*uv[1][1] + w2*uv[2][1]
    tx = np.clip((su*TW).astype(int), 0, TW-1)
    ty = np.clip(((1-sv)*TH).astype(int), 0, TH-1)
    color[y0:y1, x0:x1][upd] = TEX[ty[upd], tx[upd]] if not FLAT else np.array([200.0,200.0,220.0])

Image.fromarray(color.astype(np.uint8)).save(out)
print("→", out)
