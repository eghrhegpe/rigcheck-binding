# 脸部 UV 岛定位 + 贴图裁剪：解 OBJ vt/f/v，按 UV 邻接分岛，
# 岛 -> 3D 质心投影 z 高度带判头区，脸岛（皮肤色占优）裁出 4K 贴图区。
# 纯 Python（json/os/sys），无 numpy 依赖（.work 私有试验件）。
import json, os, sys
from collections import defaultdict

OBJ = sys.argv[1] if len(sys.argv) > 1 else "休闲服/生成源（tripo3d-p2）/贴图生成（4Kpbr）/常陆茉子-休闲服-v3_4K.obj"
OUT = sys.argv[2] if len(sys.argv) > 2 else ".work/uvfix/face_islands.json"

vt, v, faces = [], [], []  # vt: [(u,v)], v: [(x,y,z)], faces: [((vi,ti),(vi,ti),(vi,ti))]
for ln in open(OBJ, "r", encoding="utf-8", errors="replace"):
    p = ln.split()
    if not p:
        continue
    if p[0] == "v":
        v.append(tuple(float(x) for x in p[1:4]))
    elif p[0] == "vt":
        vt.append((float(p[1]), float(p[2])))
    elif p[0] == "f":
        f = []
        for tok in p[1:]:
            a = tok.split("/")
            vi, ti = int(a[0]), int(a[1]) if len(a) > 1 and a[1] else 0
            f.append((vi - 1 if vi > 0 else len(v) + vi, ti - 1 if ti > 0 else len(vt) + ti))
        faces.append(f)

# 顶点索引 -> 面共享（按顶点连通粗分壳）；岛按 vt 邻接（共享 vt 的面同岛）
v2f = defaultdict(list)
for fi, f in enumerate(faces):
    for vi, ti in f:
        v2f[vi].append(fi)

# vt -> faces
t2f = defaultdict(list)
for fi, f in enumerate(faces):
    for vi, ti in f:
        t2f[ti].append(fi)

# UV 岛：vt 共享图连通分量
parent = list(range(len(vt)))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb

for ti, fl in t2f.items():
    for fi in fl[1:]:
        for vi, t2 in faces[fi]:
            union(fl[0] and ti, t2) if False else None
# 简化：面内所有 vt 两两 union
for f in faces:
    ts = [ti for _, ti in f]
    for k in range(1, len(ts)):
        union(ts[0], ts[k])

islands = defaultdict(list)  # root -> [vt idx]
for ti in range(len(vt)):
    islands[find(ti)].append(ti)

# 每岛：UV bbox + 3D 质心（面质心平均，z 高度带判头区）
zs = [c[2] for c in v]
zmin, zmax = min(zs), max(zs)
H = zmax - zmin
report = []
for root, tis in islands.items():
    us = [vt[t][0] for t in tis]; vs = [vt[t][1] for t in tis]
    # 3D 质心：先收集该岛覆盖的顶点
    pts3 = set()
    for t in tis:
        for fi in t2f[t]:
            for vi, ti in faces[fi]:
                pts3.add(vi)
    if not pts3:
        continue
    cz = sum(v[i][2] for i in pts3) / len(pts3)
    # 皮肤色判据交给后续贴图裁剪；此处先按高度带输出全部岛
    report.append({
        "root": root, "n_vt": len(tis),
        "uv_bbox": [min(us), max(us), min(vs), max(vs)],
        "px_bbox_4096": [round(min(us)*4096), round(max(us)*4096), round(min(vs)*4096), round(max(vs)*4096)],
        "z_band": round((cz - zmin)/H, 3) if H else 0,
        "n_v3": len(pts3),
    })

report.sort(key=lambda r: -r["n_vt"])
json.dump({"obj": OBJ, "n_vt": len(vt), "n_faces": len(faces), "n_islands": len(report),
           "islands": report}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"vt={len(vt)} faces={len(faces)} islands={len(report)}")
for r in report[:12]:
    print(f"  n_vt={r['n_vt']:>5} z_band={r['z_band']:.2f} px={r['px_bbox_4096']}")
