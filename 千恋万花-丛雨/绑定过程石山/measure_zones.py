"""丛雨 v3 外观分区测量：在交付版 congyu_animated.blend 上读网格，打印分区所需的实际数据。
不改任何东西——只测。烘底色脚本的分区规则以此为准（v3 系：脸 -Y、臂 ±X、腿 ±X 分开）。
用法: blender -b --factory-startup --python measure_zones.py
"""
import bpy
import numpy as np

ob = bpy.data.objects["congyu_body"]
me = ob.data
print("verts:", len(me.vertices), "polys:", len(me.polygons),
      "uv_layers:", len(me.uv_layers), "mats:", len(me.materials))

co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
x, y, z = P[:, 0], P[:, 1], P[:, 2]
print("bbox x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f" % (x.min(), x.max(), y.min(), y.max(), z.min(), z.max()))

def band(tag, m):
    if m.sum() == 0:
        print(f"{tag}: n=0"); return
    print(f"{tag}: n={m.sum():5d}  x[%+.3f,%+.3f] y[%+.3f,%+.3f] z[%+.3f,%+.3f]" %
          (x[m].min(), x[m].max(), y[m].min(), y[m].max(), z[m].min(), z[m].max()))

# --- 头部/脸/发 ---
band("head z>0.76", z > 0.76)
band("face(front y<-.05,z>.78)", (z > 0.78) & (y < -0.05))
band("crown z>0.90", z > 0.90)
# 长发垂躯干两侧：|x|>0.10 且不在臂带（臂带 z 0.70-0.77）
band("hair veil |x|>.10 z.35-.70", (np.abs(x) > 0.10) & (z > 0.35) & (z < 0.70))
band("hair back y>+.08 z.76-.95", (y > 0.08) & (z > 0.76) & (z < 0.95))
# --- 臂/袖（水平 ±X，z≈0.73）---
band("arm band z.68-.78", (z > 0.68) & (z < 0.78) & (np.abs(x) > 0.09))
band("  outer |x|>.26", (z > 0.68) & (z < 0.78) & (np.abs(x) > 0.26))
band("  sleeve bulk |x|.09-.30", (z > 0.60) & (z < 0.82) & (np.abs(x) > 0.09) & (np.abs(x) < 0.30))
# --- 躯干/腰封/裙 ---
band("torso .45<z<.68 |x|<.14", (z > 0.45) & (z < 0.68) & (np.abs(x) < 0.14))
band("obi .40<z<.56", (z > 0.40) & (z < 0.56))
band("obi front y<-.08 .40<z<.56", (z > 0.40) & (z < 0.56) & (y < -0.08))
band("skirt .25<z<.42", (z > 0.25) & (z < 0.42))
band("skirt lower .18<z<.28", (z > 0.18) & (z < 0.28))
# --- 腿/袜/鞋 ---
band("legs z<.26 |x|<.12", (z < 0.26) & (np.abs(x) < 0.12))
band("shoes z<.06", z < 0.06)
# 每 5cm 一层横向范围，看轮廓转折点
print("\nz-slice extents (|x|max, y-range):")
for z0 in np.arange(0.0, 1.0, 0.05):
    m = (z >= z0) & (z < z0 + 0.05)
    if m.sum() == 0:
        continue
    print("  z %.2f-%.2f n=%5d |x|max=%.3f  y[%+.3f,%+.3f]" %
          (z0, z0 + 0.05, m.sum(), np.abs(x[m]).max(), y[m].min(), y[m].max()))
