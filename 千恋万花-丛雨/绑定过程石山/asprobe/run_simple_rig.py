# -*- coding: utf-8 -*-
"""用一副贴合网格的 20 骨人形骨架跑 bind，检验『骨骼侧』是否是瓶颈。"""
import sys, os, time
import numpy as np

HERE = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe"
sys.path.insert(0, os.path.join(HERE, "core"))
import autoskin_core as a

d = np.load(os.path.join(HERE, "obj_C_rot.npz"), allow_pickle=True)
v = d["verts"].astype(np.float32)
t = d["tris"].astype(np.int32)
e = d["edges"].astype(np.int64)

# 名字, head, tail, 父索引
B = [
    ("root",     (0, 0, 0.50), (0, 0, 0.55), -1),
    ("spine1",   (0, 0, 0.55), (0, 0, 0.62), 0),
    ("spine2",   (0, 0, 0.62), (0, 0, 0.70), 1),
    ("neck",     (0, 0, 0.70), (0, 0, 0.78), 2),
    ("head",     (0, 0, 0.78), (0, 0, 0.95), 3),
    ("clav.L",   (0.02, 0, 0.72), (0.10, 0, 0.72), 2),
    ("arm.L",    (0.10, 0, 0.72), (0.22, 0, 0.72), 5),
    ("forearm.L",(0.22, 0, 0.72), (0.31, 0, 0.72), 6),
    ("hand.L",   (0.31, 0, 0.72), (0.37, 0, 0.72), 7),
    ("clav.R",   (-0.02, 0, 0.72), (-0.10, 0, 0.72), 2),
    ("arm.R",    (-0.10, 0, 0.72), (-0.22, 0, 0.72), 9),
    ("forearm.R",(-0.22, 0, 0.72), (-0.31, 0, 0.72), 10),
    ("hand.R",   (-0.31, 0, 0.72), (-0.37, 0, 0.72), 11),
    ("thigh.L",  (0.075, 0, 0.50), (0.075, 0, 0.28), 0),
    ("shin.L",   (0.075, 0, 0.28), (0.075, 0, 0.07), 13),
    ("foot.L",   (0.075, 0, 0.07), (0.075, 0.10, 0.02), 14),
    ("thigh.R",  (-0.075, 0, 0.50), (-0.075, 0, 0.28), 0),
    ("shin.R",   (-0.075, 0, 0.28), (-0.075, 0, 0.07), 16),
    ("foot.R",   (-0.075, 0, 0.07), (-0.075, 0.10, 0.02), 17),
]
names = [b[0] for b in B]
heads = np.array([b[1] for b in B], np.float32)
tails = np.array([b[2] for b in B], np.float32)
parent = np.array([b[3] for b in B], np.int64)
full_segments = np.stack([heads, tails], 1).astype(np.float32)
deform = np.ones(len(B), bool)

a.set_bind_env(16 * 1024 ** 3, 64, 4)
g = a.bind_grid(v, 64, e)
sess = a.BindSession()
cloud, bvh, s = sess.cloud_for(v, t, np.array(g["bbox_min"], np.float32),
                               np.array(g["bbox_max"], np.float32), 64, 2, 4, True, 0.5, True)
prep = sess.bones_for(heads, tails, parent, "2,14,6,14,6")
print("cloud", cloud.n_points, "cone_mask", int(prep["cone_mask"].sum()), "/", len(B),
      "r_mid", np.round(prep["r_mid"], 3))

base = dict(coarse_res=64, top_k=4, max_depth=4, refine_multiplier=2, fill_interior=True,
            jacobi_iters=20, auto_iters=True, auto_iters_cap=4,
            stop_moving=0.001, stop_moving_fine=0.0001, quality="medium",
            sample_k=16, fmg_iters=2, refine_iters_ratio=4, edge_cull=0.1,
            bleed_threshold=0.5, bucket_shape="2,14,6,14,6", winding_threshold=0.5,
            ghost_cull=True, sample_kernel="linear", sample_volume=True,
            finger_isolate=False, finger_isolate_thresh=0.5, finger_isolate_smooth=1,
            spine_shapes=[0] * len(B), spine_from_names=False,
            trunk_seed_edge=0.5, trunk_seed_lat=0.5, trunk_seed_lat_pow=2.0,
            use_gpu=False, check_coverage=False, min_coverage_frac=0.0)

t0 = time.time()
r = a.bind(a.BindSession(), v, t, e, names, heads, tails, parent,
           names, parent, deform, full_segments, **base)
w = r["vertex_weights"]; bn = r["vertex_bones"]
nz = (w > 0).any(1)
print(f"[done] {time.time()-t0:.1f}s points={r['n_points']} rows>0={int(nz.sum())}/{len(w)} "
      f"({100.0*nz.sum()/len(w):.1f}%) bones_used={len(np.unique(bn[nz]))} coarse={r['iters_coarse']} fine={r['iters_fine']}")
if nz.sum():
    print("  weighted verts bbox", v[nz].min(0).round(3), v[nz].max(0).round(3))
