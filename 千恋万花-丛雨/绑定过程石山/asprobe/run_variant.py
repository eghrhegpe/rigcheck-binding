# -*- coding: utf-8 -*-
"""对指定网格样本跑 autoskin bind，打印覆盖率与结果。用法: python run_variant.py obj_A.npz"""
import sys, os, time, re, json
import numpy as np

HERE = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\asprobe"
sys.path.insert(0, os.path.join(HERE, "core"))
import autoskin_core as a

variant = sys.argv[1]
d = np.load(os.path.join(HERE, variant), allow_pickle=True)
sk = np.load(os.path.join(HERE, "congyu_mesh_bones.npz"), allow_pickle=True)

verts = d["verts"].astype(np.float32)
tris = d["tris"].astype(np.int32)
edges = d["edges"].astype(np.int64)
names = [str(x) for x in sk["bone_names"]]
heads = sk["heads"].astype(np.float32)
tails = sk["tails"].astype(np.float32)
parent = sk["parent_idx"].astype(np.int64)
full_names = [str(x) for x in sk["full_names"]]
full_parent = sk["full_parent"].astype(np.int64)
full_deform = sk["full_deform"].astype(bool)
full_segments = sk["full_segments"].astype(np.float32)

print(f"== {variant}: verts {verts.shape} tris {tris.shape} bones {len(names)}/{len(full_names)}")

a.set_bind_env(16 * 1024 ** 3, 64, 4)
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
try:
    r = a.bind(sess, verts, tris, edges, names, heads, tails, parent,
               full_names, full_parent, full_deform, full_segments, **base)
    dt = time.time() - t
    w = np.asarray(r["weights"]); b = np.asarray(r["bones"])
    print(f"[OK] {dt:.1f}s weights={w.shape} bones={b.shape}")
    np.savez(os.path.join(HERE, variant.replace('.npz', '_weights.npz')),
             weights=w, bones=b, bone_names=np.array(names, dtype=object))
    nz = (w > 0).sum(1) if w.ndim == 2 else None
    print("  per-vert bone count: mean %.2f  max %d  zero-weight verts %d"
          % (nz.mean(), nz.max(), int((nz == 0).sum())))
    used = np.unique(np.where(w > 0)[1]) if w.ndim == 2 else []
    print("  bones used:", len(used), "of", len(names))
except BaseException as ex:
    dt = time.time() - t
    msg = str(ex)
    m = re.search(r"reached only (\d+) of (\d+)", msg)
    if m:
        cov = int(m.group(1)); tot = int(m.group(2))
        print(f"[COVERAGE FAIL] {dt:.1f}s  {cov}/{tot} = {100.0*cov/tot:.2f}%")
    else:
        print(f"[ERR] {dt:.1f}s {type(ex).__name__}: {msg[:300]}")
