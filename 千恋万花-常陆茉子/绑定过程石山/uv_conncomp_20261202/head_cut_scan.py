"""head_cut_scan.py — 一次性：列出 v3 白模每个焊后壳的高度/面积，判断切口平面与跨带壳。

用法: python -I head_cut_scan.py <obj> [--cut 0.72]
"""
import sys, os
sys.path.insert(0, r"D:/GameDev/assets-3d-model/_rigcheck")
import numpy as np
import rigcheck_util

path = sys.argv[1]
CUT = float(sys.argv[sys.argv.index("--cut")+1]) if "--cut" in sys.argv else 0.72

nv, (xs, ys, zs), faces, remap, n_weld = rigcheck_util.load_obj_faces(path)
P = np.array(list(zip(xs, ys, zs)), dtype=np.float64)
parent = list(range(nv+1))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
for f in faces:
    base = remap.get(f[0], f[0])
    for v in f[1:]:
        ra, rb = find(base), find(remap.get(v, v))
        if ra != rb: parent[rb] = ra
shell_of = {}
for v in range(1, nv+1):
    r = find(remap.get(v, v))
    shell_of.setdefault(r, len(shell_of))

area = {}; lo = {}; hi = {}; npts = {}
for f in faces:
    sh = shell_of[find(remap.get(f[0], f[0]))]
    pts = [P[v-1] for v in f]
    for i in range(len(pts)):
        for j in range(i+1, len(pts)):
            area[sh] = area.get(sh, 0.0) + 0.5*float(np.linalg.norm(np.cross(pts[i]-pts[0], pts[j]-pts[0])))
    lo.setdefault(sh, [1e18]*3); hi.setdefault(sh, [-1e18]*3); npts[sh] = npts.get(sh, 0)
    for p in pts:
        npts[sh] += 1
        for k in range(3):
            lo[sh][k] = min(lo[sh][k], p[k]); hi[sh][k] = max(hi[sh][k], p[k])

ext = P.max(axis=0)-P.min(axis=0)
up = int(np.argmax(ext)); H = float(ext[up]); base = P.min(axis=0)[up]
tot = sum(area.values())
print("up_axis", "XYZ"[up], "H", round(H,4), "shells", len(shell_of), "cut_frac", CUT)
print("%4s %8s %8s %8s %8s %8s" % ("shell", "loF", "hiF", "midF", "area%", "npts"))
rows = []
for sh in area:
    loF = (lo[sh][up]-base)/H; hiF = (hi[sh][up]-base)/H
    rows.append((sh, loF, hiF, (loF+hiF)/2, area[sh]/tot*100, npts[sh]))
for r in sorted(rows, key=lambda x: -x[3]):
    tag = "HEAD" if r[1] >= CUT else ("SPAN" if r[2] > CUT else "body")
    print("%4d %8.3f %8.3f %8.3f %8.3f %8d  %s" % (r[0], r[1], r[2], r[3], r[4], r[5], tag))
head = [r for r in rows if r[1] >= CUT]
span = [r for r in rows if r[1] < CUT <= r[2]]
body = [r for r in rows if r[2] <= CUT]
print("HEAD shells", len(head), "area%", round(sum(r[4] for r in head),2))
print("SPAN shells", len(span), "area%", round(sum(r[4] for r in span),2))
print("body shells", len(body), "area%", round(sum(r[4] for r in body),2))
