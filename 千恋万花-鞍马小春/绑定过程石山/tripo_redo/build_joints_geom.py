"""小春几何重建 joints_geom.json：ARP 对小春整体检测失败（肩贴地、骨盆挤头顶），
但 mesh 是标准对称 T-pose。用顶点云量测值重建关节 (x,z)，y 沿用 ARP 帧保持前后一致。
每个关节框定 z 带比例 + x 侧向/范围，取簇质心。
"""
import bpy
import json

OBJ = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\refit\d3771a619ecd0f09b9baed24d4f00bee.obj"
ARP = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\joints.json"
OUT = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\joints_geom.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=OBJ)
m = [o for o in bpy.data.objects if o.type == "MESH"][0]
pts = [m.matrix_world @ v.co for v in m.data.vertices]
zs = [p.z for p in pts]
zmin, zmax = min(zs), max(zs)
H = zmax - zmin

# ARP 原 y（保持前后帧一致）
arp = json.load(open(ARP, encoding="utf-8"))["joints"]


def measure(zlo, zhi, side=None, xmin_f=0.0, xmax_f=None):
    """z带[比例], side=+1/-1/None, |x|>xmin_f*H 且 |x|<xmax_f*H。返回 (x,y,z) 质心"""
    sel = [p for p in pts if zlo * H < p.z < zhi * H]
    if side:
        sel = [p for p in sel if (p.x) * side > 0]
    if xmin_f:
        sel = [p for p in sel if abs(p.x) > xmin_f * H]
    if xmax_f:
        sel = [p for p in sel if abs(p.x) < xmax_f * H]
    if not sel:
        return None
    n = len(sel)
    cx = sum(p.x for p in sel) / n
    cy = sum(p.y for p in sel) / n
    cz = sum(p.z for p in sel) / n
    return (cx, cy, cz, n)


# 关节定义: 名 -> (zlo, zhi, side, xmin_f, xmax_f)
SPEC = {
    "head_tip":      (0.96, 1.01, None, 0.0, 0.05),
    "chin":          (0.80, 0.88, None, 0.0, 0.05),
    "neck":          (0.74, 0.78, None, 0.0, 0.05),
    "pelvis":        (0.44, 0.52, None, 0.0, 0.05),
    "left_shoulder":  (0.76, 0.82, 1, 0.05, 0.20),
    "right_shoulder": (0.76, 0.82, -1, 0.05, 0.20),
    "left_elbow":    (0.70, 0.75, 1, 0.28, 0.38),
    "right_elbow":   (0.70, 0.75, -1, 0.28, 0.38),
    "left_wrist":    (0.65, 0.70, 1, 0.34, 0.42),
    "right_wrist":   (0.65, 0.70, -1, 0.34, 0.42),
    "left_hand_tip": (0.70, 0.76, 1, 0.38, 0.48),
    "right_hand_tip":(0.70, 0.76, -1, 0.38, 0.48),
    "left_thigh":    (0.44, 0.52, 1, 0.02, 0.12),
    "right_thigh":   (0.44, 0.52, -1, 0.02, 0.12),
    "left_knee":     (0.25, 0.31, 1, 0.02, 0.12),
    "right_knee":    (0.25, 0.31, -1, 0.02, 0.12),
    "left_ankle":    (0.03, 0.08, 1, 0.0, 0.12),
    "right_ankle":   (0.03, 0.08, -1, 0.0, 0.12),
}

out_joints = {}
print("=== 几何重建小春关节 (mesh帧) ===")
mesh_frame = {}
for name, (zlo, zhi, side, xlo, xhi) in SPEC.items():
    r = measure(zlo, zhi, side, xlo, xhi)
    if r is None:
        print("  %-16s 量测空" % name)
        continue
    cx, cy, cz, n = r
    mesh_frame[name] = (cx, cy, cz)
    print("  %-16s n=%5d (%+.4f, %+.4f, %.4f)" % (name, n, cx, cy, cz))

# mesh帧 → ARP帧：绕Z转180°（ARP对原始obj做了 yaw180 转正，smart_metarig 期望ARP帧）
# 旋转180°: (x,y,z)->(-x,-y,z)
import math
out_joints = {}
for name, (cx, cy, cz) in mesh_frame.items():
    out_joints[name] = [round(-cx, 5), round(-cy, 5), round(cz, 5)]

# bbox: 复用 ARP 原 bbox（身高轴与mesh一致）
bbox_src = json.load(open(ARP, encoding="utf-8")).get("bbox", {})

# 对称校验
print("\n=== 对称校验 (x镜像和≈0, z差≈0) ===")
ok = True
for L, R in [("left_shoulder", "right_shoulder"), ("left_elbow", "right_elbow"),
             ("left_wrist", "right_wrist"), ("left_hand_tip", "right_hand_tip"),
             ("left_thigh", "right_thigh"), ("left_knee", "right_knee"),
             ("left_ankle", "right_ankle")]:
    l, r = out_joints[L], out_joints[R]
    xs = l[0] + r[0]
    zd = r[2] - l[2]
    bad = abs(xs) > 0.03 or abs(zd) > 0.03
    ok = ok and not bad
    print("  %-14s x镜像和=%+.4f z差=%+.4f %s" % (L[5:], xs, zd, "★" if bad else "OK"))

import os
json.dump({"frame": "ARP (+Z up, facing -Y, yaw180 applied)",
           "method": "geometric vertex cloud (mesh-frame measured, rotated 180 to ARP frame)",
           "bbox": bbox_src,
           "joints": out_joints},
          open(OUT, "w", encoding="utf-8"), indent=2)
print("\nSAVED", OUT, "对称:", "PASS" if ok else "FAIL")
