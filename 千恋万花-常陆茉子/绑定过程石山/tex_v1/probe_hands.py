"""probe_hands.py — 手区顶点色读数：确认裙子 z 带是否把手染青"""
import bpy
import numpy as np

ob = bpy.data.objects["Matsuri_Body"]
me = ob.data
n = len(me.vertices)
co = np.empty(n * 3)
me.vertices.foreach_get("co", co)
p = co.reshape(-1, 3)
x, y, z = p[:, 0], p[:, 1], p[:, 2]
cols = np.empty(n * 4)
me.color_attributes["vc"].data.foreach_get("color", cols)
cols = cols.reshape(-1, 4)

def near(c, t):
    return float(np.mean(np.abs(c - np.array(t)).sum(1) < 0.05))

TEAL = (0.075, 0.135, 0.145)
SKIN = (0.8, 0.55, 0.44)
WHITE = (0.9, 0.9, 0.88)

for lo, hi in [(0.15, 0.20), (0.20, 0.25), (0.25, 0.31)]:
    m = (np.abs(x) >= lo) & (np.abs(x) < hi) & (z < 0.62) & (z > 0.40)
    if m.sum() == 0:
        print(f"|x| {lo:.2f}-{hi:.2f}: empty")
        continue
    c = cols[m][:, :3]
    print(f"|x| {lo:.2f}-{hi:.2f}: n={int(m.sum())} z[{z[m].min():.3f},{z[m].max():.3f}] "
          f"y[{y[m].min():+.3f},{y[m].max():+.3f}] "
          f"teal={near(c, TEAL):.2f} skin={near(c, SKIN):.2f} white={near(c, WHITE):.2f}")

# 裙子最宽处的 x 分布（z 0.465-0.60，|x|<0.24 排除手臂）
m = (z <= 0.60) & (z > 0.465) & (np.abs(x) < 0.24)
print(f"skirt inner band n={int(m.sum())} |x|max={np.abs(x[m]).max():.3f}")
# 手臂最外侧顶点的确切 z / y
m = np.abs(x) > 0.24
print(f"outer arm/hand n={int(m.sum())} z[{z[m].min():.3f},{z[m].max():.3f}] y[{y[m].min():+.3f},{y[m].max():+.3f}]")
