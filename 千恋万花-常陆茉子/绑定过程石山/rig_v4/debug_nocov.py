"""debug_nocov.py — 定位无权重顶点：z 分布 + 空间聚类"""
import bpy, sys
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=argv[argv.index("--blend") + 1])
mesh = bpy.data.objects["Matsuri_Body"]
vg = {g.index for g in mesh.vertex_groups}
nc = [v for v in mesh.data.vertices
      if not any(gr.weight > 0 for gr in v.groups if gr.group in vg)]
print(f"[nocov] {len(nc)}/{len(mesh.data.vertices)}")
import collections
zb = collections.Counter(round((v.co.z)*10)/10 for v in nc)
for z in sorted(zb): print(f"[z] {z:+.1f} : {zb[z]}")
xs = [v.co.x for v in nc]; ys = [v.co.y for v in nc]; zs=[v.co.z for v in nc]
print(f"[bbox] x[{min(xs):+.3f},{max(xs):+.3f}] y[{min(ys):+.3f},{max(ys):+.3f}] z[{min(zs):+.3f},{max(zs):+.3f}]")
