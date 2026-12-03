"""补刷无权重顶点（2026-11-28）

背景：Rigify heat 没覆盖到头部 13 个孤立小块（睫毛/眉毛薄片条等，z 0.71–0.90），
GLB 导出时它们被 glTF 导出器挂到 neutral_bone → seam_slip 同壳错位 694mm。
手法：对每个无权重顶点，找同网格里带权重的最近顶点（BVH 最近点），继承其
主导骨（权重 1.0）。头部小块的近邻自然是眉/颊/额一带的 DEF 骨，无需人工挑骨。

用法：
  blender -b fangnai_rigged_final.blend --python fix_unweighted.py -- --out fangnai_rigged_fixed.blend
"""
import sys
import bpy
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = argv[argv.index("--out") + 1] if "--out" in argv else None

ob = bpy.data.objects["fangnai_v1_fixed"]
me = ob.data

unw_idx = [v.index for v in me.vertices if not any(g.weight > 1e-6 for g in v.groups)]
print("unweighted:", len(unw_idx))
if not unw_idx:
    print("NOTHING_TO_FIX")
    bpy.ops.wm.save_as_mainfile(filepath=out_path) if out_path else None
    sys.exit(0)

# 主导骨：每个有权重顶点取权重最大的骨
vgroup_names = [g.name for g in ob.vertex_groups]
dom = {}
for v in me.vertices:
    best, bw = None, 0.0
    for g in v.groups:
        if g.weight > bw:
            best, bw = vgroup_names[g.group], g.weight
    if best is not None:
        dom[v.index] = best

# BVH 只建在带权重的顶点上：把每个带权顶点当独立微型面不可行，
# 直接用顶点坐标 KD 近邻——Blender 内置没有 KD，用 BVHTree 包一个退化面也行，
# 但最简单可靠的还是 O(n·m) 暴力最近邻（26k × 692 ≈ 1800 万次，向量化做）
import numpy as np
all_co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", all_co)
all_co = all_co.reshape(-1, 3)

weighted_idx = np.array(sorted(dom.keys()))
wco = all_co[weighted_idx]
uco = all_co[unw_idx]

# 分块最近邻，避免 692×26k 一次性算太大其实没问题，直接算
d2 = ((uco[:, None, :] - wco[None, :, :]) ** 2).sum(-1)
nearest = d2.argmin(axis=1)

# 写顶点组
for k, vi in enumerate(unw_idx):
    bone = dom[weighted_idx[nearest[k]]]
    gi = ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
    gi.add([vi], 1.0, "REPLACE")

# 复核
remain = [v.index for v in me.vertices if not any(g.weight > 1e-6 for g in v.groups)]
print("remaining unweighted:", len(remain))

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("saved →", out_path)
