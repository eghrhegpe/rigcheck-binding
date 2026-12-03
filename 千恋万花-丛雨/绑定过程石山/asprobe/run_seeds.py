# -*- coding: utf-8 -*-
"""只跑 seeds 可视化，比对种子几何与网格 bbox，判断是否空间错位。"""
import sys
import numpy as np

sys.path.insert(0, r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe\core")
import autoskin_core as a

OUT = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe"
d = np.load(OUT + r"\congyu_mesh_bones.npz", allow_pickle=True)
v = d["verts"].astype(np.float32); t = d["tris"].astype(np.int32); e = d["edges"].astype(np.int64)
names = [str(x) for x in d["bone_names"]]
h = d["heads"].astype(np.float32); tl = d["tails"].astype(np.float32)
p = d["parent_idx"].astype(np.int64)
fn = [str(x) for x in d["full_names"]]
fp = d["full_parent"].astype(np.int64); fd = d["full_deform"].astype(bool)
fs = d["full_segments"].astype(np.float32)

RES = int(sys.argv[1]) if len(sys.argv) > 1 else 32
a.set_bind_env(16 * 1024 ** 3, 64, 4)
base = dict(coarse_res=RES, top_k=4, max_depth=2, refine_multiplier=2, fill_interior=True,
            jacobi_iters=20, auto_iters=True, auto_iters_cap=4,
            stop_moving=0.001, stop_moving_fine=0.0001, quality="medium",
            sample_k=16, fmg_iters=2, refine_iters_ratio=4, edge_cull=0.1,
            bleed_threshold=0.5, bucket_shape="2,14,6,14,6", winding_threshold=0.5,
            ghost_cull=True, sample_kernel="nearest", sample_volume=True,
            finger_isolate=True, finger_isolate_thresh=0.5, finger_isolate_smooth=1,
            spine_shapes=[0] * len(names), spine_from_names=False,
            trunk_seed_edge=0.5, trunk_seed_lat=0.5, trunk_seed_lat_pow=2.0,
            use_gpu=False, check_coverage=False, min_coverage_frac=0.99)

sess = a.BindSession()
r = a.bind(sess, v, t, e, names, h, tl, p, fn, fp, fd, fs, viz="seeds", **base)
print("bones_shown:", r["bones_shown"], " cloud_hit:", r["cloud_hit"], " voxels:", r["voxels"])

sk = r.get("skeleton")
if isinstance(sk, dict) and "verts" in sk:
    sv = np.asarray(sk["verts"], dtype=np.float32)
    print("skeleton display verts:", sv.shape, "bbox", sv.min(0).round(3), sv.max(0).round(3))
cu = r.get("cubes")
if isinstance(cu, dict) and "verts" in cu:
    cv = np.asarray(cu["verts"], dtype=np.float32)
    print("cloud display verts:", cv.shape, "bbox", cv.min(0).round(3), cv.max(0).round(3))
print("MESH bbox", v.min(0).round(3), v.max(0).round(3))
print("BONE heads bbox", h.min(0).round(3), h.max(0).round(3))
