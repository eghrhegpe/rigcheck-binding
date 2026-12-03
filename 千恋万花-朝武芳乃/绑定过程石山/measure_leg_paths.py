"""量交付网格两条腿的真实路径（髋/膝/踝/趾），供重摆 metarig 腿骨用。

背景：芳乃 sym 线的腿骨是 ARP 检测 + 镜像修补的结果，两条链互相跨中线，
权重也错配（thigh.R 绑到裙摆、foot.R 绑到另一条腿的鞋）。
本脚本只测不改：从交付 blend 的网格里把两条腿各自分簇，逐高度带取质心。

输出：_rigcheck/reports/fangnai_leg_paths.json
"""
import bpy
import sys
import json
from collections import defaultdict

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
blend = argv[0]
out = argv[1] if len(argv) > 1 else ""

bpy.ops.wm.open_mainfile(filepath=blend)
body = max((o for o in bpy.data.objects if o.type == "MESH" and "WGT-" not in o.name),
           key=lambda o: len(o.data.vertices))
mw = body.matrix_world
print("MESH", body.name, len(body.data.vertices))

pts = [(mw @ v.co) for v in body.data.vertices]

# 1) 取踝部（z<0.12）顶点，按横向 x 做 2-means 分成两条腿
ank = [p for p in pts if p.z < 0.12]
xs = sorted(p.x for p in ank)
# 找直方图里的两个峰：简单起见用 1D 2-means（x 方向）
import random
c = [min(xs), max(xs)]
for _ in range(30):
    g0 = [p for p in ank if abs(p.x - c[0]) <= abs(p.x - c[1])]
    g1 = [p for p in ank if abs(p.x - c[0]) > abs(p.x - c[1])]
    if not g0 or not g1:
        break
    c = [sum(p.x for p in g0) / len(g0), sum(p.x for p in g1) / len(g1)]
print("2-means centers x:", [round(v, 4) for v in c])
# 归属
assign = []
for p in ank:
    assign.append((p, 0 if abs(p.x - c[0]) <= abs(p.x - c[1]) else 1))
legs = [[p for p, g in assign if g == 0], [p for p, g in assign if g == 1]]
for i, lg in enumerate(legs):
    print(f"leg{i}: n={len(lg)} meanx={sum(p.x for p in lg)/len(lg):+.4f}")

# 2) 每条腿按高度带取质心（x 横向, y 深度, z 高度）
BANDS = [("hip", 0.42, 0.50), ("thigh_hi", 0.33, 0.42), ("knee", 0.24, 0.32),
         ("shin_lo", 0.14, 0.22), ("ankle", 0.06, 0.12), ("foot", 0.00, 0.05)]
out_rows = []
for i, lg in enumerate(legs):
    lx = sum(p.x for p in lg) / len(lg)
    rows = {}
    for tag, z0, z1 in BANDS:
        sub = [p for p in pts if z0 <= p.z < z1 and abs(p.x - lx) < 0.06]
        if not sub:
            continue
        # 只取靠近这条腿横向中心的一簇
        sub.sort(key=lambda p: abs(p.x - lx))
        sub = sub[:max(1, len(sub) // 2)]
        rows[tag] = {
            "n": len(sub),
            "x": round(sum(p.x for p in sub) / len(sub), 4),
            "y": round(sum(p.y for p in sub) / len(sub), 4),
            "z": round(sum(p.z for p in sub) / len(sub), 4),
        }
    out_rows.append({"leg": i, "center_x": round(lx, 4), "bands": rows})
    print(f"--- leg{i} (center x={lx:+.4f}) ---")
    for tag, _, _ in BANDS:
        if tag in rows:
            r = rows[tag]
            print(f"   {tag:<9} n={r['n']:<6} x={r['x']:+.4f} y={r['y']:+.4f} z={r['z']:+.4f}")

# 3) 脚尖：每条腿最低、最前的点
for i, lg in enumerate(legs):
    toe = min(lg, key=lambda p: (p.z, -p.y))
    heel = min(lg, key=lambda p: (p.z, p.y))
    print(f"leg{i} lowest-front=({toe.x:+.4f},{toe.y:+.4f},{toe.z:+.4f})  lowest-back=({heel.x:+.4f},{heel.y:+.4f},{heel.z:+.4f})")

doc = {"blend": blend, "mesh": body.name, "legs": out_rows}
if out:
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("WROTE", out)
