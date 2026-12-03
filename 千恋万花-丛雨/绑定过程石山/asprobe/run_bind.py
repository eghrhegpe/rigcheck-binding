# -*- coding: utf-8 -*-
"""对丛雨网格跑 autoskin_core.bind，输出权重 npz。"""
import sys
import time
import numpy as np

sys.path.insert(0, r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe\core")
import autoskin_core as a

OUT = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe"
d = np.load(OUT + r"\congyu_mesh_bones.npz", allow_pickle=True)

verts = d["verts"].astype(np.float32)
tris = d["tris"].astype(np.int32)
edges = d["edges"].astype(np.int64)
names = [str(x) for x in d["bone_names"]]
heads = d["heads"].astype(np.float32)
tails = d["tails"].astype(np.float32)
parent = d["parent_idx"].astype(np.int64)
full_names = [str(x) for x in d["full_names"]]
full_parent = d["full_parent"].astype(np.int64)
full_deform = d["full_deform"].astype(bool)
full_segments = d["full_segments"].astype(np.float32)

print(f"mesh {verts.shape} tris {tris.shape} bones {len(names)} full {len(full_names)}")

RAM = 16 * 1024 ** 3
a.set_bind_env(RAM, 64, 4)

base = dict(coarse_res=64, top_k=4, max_depth=4, refine_multiplier=2, fill_interior=True,
            jacobi_iters=20, auto_iters=True, auto_iters_cap=4,
            stop_moving=0.001, stop_moving_fine=0.0001, quality="medium",
            sample_k=16, fmg_iters=2, refine_iters_ratio=4, edge_cull=0.1,
            bleed_threshold=0.5, bucket_shape="2,14,6,14,6", winding_threshold=0.5,
            ghost_cull=True, sample_kernel="linear", sample_volume=True,
            finger_isolate=True, finger_isolate_thresh=0.5, finger_isolate_smooth=1,
            spine_shapes=[0] * len(names), spine_from_names=False,
            trunk_seed_edge=0.5, trunk_seed_lat=0.5, trunk_seed_lat_pow=2.0,
            use_gpu=False, check_coverage=True, min_coverage_frac=0.99)

sess = a.BindSession()
t = time.time()
r = a.bind(sess, verts, tris, edges, names, heads, tails, parent,
           full_names, full_parent, full_deform, full_segments, **base)
dt = time.time() - t

print(f"[OK] {dt:.2f}s  ->  {type(r).__name__}")
if isinstance(r, dict):
    for k, v in r.items():
        if isinstance(v, np.ndarray):
            print(f"   {k}: shape={v.shape} dtype={v.dtype}")
        elif isinstance(v, dict):
            print(f"   {k}: dict keys={list(v.keys())[:8]}")
        else:
            print(f"   {k}: {v!r}"[:200])
    w = r.get("weights")
    b = r.get("bones")
    if w is not None:
        np.savez(OUT + r"\congyu_weights.npz", weights=np.asarray(w), bones=np.asarray(b),
                 bone_names=np.array(names, dtype=object))
        w = np.asarray(w)
        used = np.unique(w[w >= 0]) if w.dtype.kind in "iu" else None
        print("   saved. weights min/max", w.min(), w.max())
        if used is not None:
            print("   used bone idx:", used[:20], "count", len(used))
