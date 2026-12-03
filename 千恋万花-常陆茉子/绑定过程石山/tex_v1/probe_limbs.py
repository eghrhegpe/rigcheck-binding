"""probe_limbs.py — 按主导顶点组（DEF 骨）统计手臂/手/裙区，给 stageE 改规则定标"""
import bpy
import numpy as np

ob = bpy.data.objects["Matsuri_Body"]
me = ob.data
n = len(me.vertices)
co = np.empty(n * 3)
me.vertices.foreach_get("co", co)
p = co.reshape(-1, 3)
x, y, z = p[:, 0], p[:, 1], p[:, 2]

gname = {g.index: g.name for g in ob.vertex_groups}
dom = []
for v in me.vertices:
    if v.groups:
        g = max(v.groups, key=lambda gg: gg.weight)
        dom.append(gname.get(g.group, ""))
    else:
        dom.append("")
dom = np.array(dom)

for key in ("upper_arm", "forearm", "hand", "palm", "DEF-f_", "thigh", "hips", "spine"):
    m = np.array([key in d for d in dom])
    if m.sum() == 0:
        print(f"{key}: 0")
        continue
    print(f"{key}: n={int(m.sum())} z[{z[m].min():.3f},{z[m].max():.3f}] "
          f"|x|[{np.abs(x[m]).min():.3f},{np.abs(x[m]).max():.3f}] "
          f"y[{y[m].min():+.3f},{y[m].max():+.3f}]")

# 手（hand/palm/finger）与裙（thigh/hips/spine）在 z 0.465-0.62 的 x 重叠检查
handm = np.array([any(k in d for k in ("hand", "palm", "DEF-f_")) for d in dom])
skirtm = np.array([any(k in d for k in ("thigh", "hips")) for d in dom]) & (z <= 0.62) & (z > 0.43)
print(f"[overlap] hand n={int(handm.sum())} skirtband n={int(skirtm.sum())} "
      f"skirt |x|max={np.abs(x[skirtm]).max():.3f}")
# 前臂骨 z 分布（定袖口带）
fore = np.array(["forearm" in d for d in dom])
if fore.sum():
    zs = np.sort(z[fore])
    print(f"[forearm] z p10={zs[int(len(zs)*0.1)]:.3f} p50={zs[len(zs)//2]:.3f} p90={zs[int(len(zs)*0.9)]:.3f}")
