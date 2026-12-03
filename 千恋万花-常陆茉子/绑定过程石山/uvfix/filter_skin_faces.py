# 只保留「贴图采样为肤色」的面，写新 OBJ；用于判定脸上棕纹是几何(发丝)还是贴图串色
# 用法: python filter_skin_faces.py <in.obj> <basecolor.jpg> <out.obj>
import sys
import numpy as np
from PIL import Image

IN, TEX, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
img = np.asarray(Image.open(TEX).convert("RGB"), dtype=np.uint8)
H, W = img.shape[:2]

v, vt, faces, mtl = [], [], [], []
for ln in open(IN, "r", encoding="utf-8", errors="replace"):
    p = ln.split()
    if not p: continue
    if p[0] == "v": v.append(ln.rstrip("\n"))
    elif p[0] == "vt": vt.append((float(p[1]), float(p[2])))
    elif p[0] == "f": faces.append((p[1:], ln.rstrip("\n")))
    elif p[0] in ("mtllib",): mtl.append(ln.rstrip("\n"))

def is_skin(u, vi):
    x = int(u*W) % W; y = int((1.0-vi)*H) % H
    r, g, b = img[y, x]
    return r > 150 and r > g >= b and b < 220 and int(r)-int(b) > 12

kept = []
for toks, raw in faces:
    uvs = []
    for tok in toks:
        a = tok.split("/")
        if len(a) > 1 and a[1]:
            uvs.append(vt[int(a[1])-1])
    if not uvs: continue
    cu = sum(u for u, _ in uvs)/len(uvs); cv = sum(w for _, w in uvs)/len(uvs)
    if is_skin(cu, cv):
        kept.append(raw)

with open(OUT, "w", encoding="utf-8") as f:
    for m in mtl: f.write(m+"\n")
    for ln in v: f.write(ln+"\n")
    for i, (u, w) in enumerate(vt): f.write(f"vt {u} {w}\n")
    for raw in kept: f.write(raw+"\n")
print(f"faces total={len(faces)} skin_kept={len(kept)}")