"""小春 mesh 几何量测：从顶点云推真实关节位置（T-pose，左右对称可互验）。
输出各肢体 z 带与 x 极值，供确定关节锚点。
"""
import bpy
from mathutils import Vector

OBJ = r"D:\GameDev\assets-3d-model\千恋万花-鞍马小春\.work\tripo_redo\refit\d3771a619ecd0f09b9baed24d4f00bee.obj"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=OBJ)
m = [o for o in bpy.data.objects if o.type == "MESH"][0]
pts = [m.matrix_world @ v.co for v in m.data.vertices]

zs = [p.z for p in pts]
zmin, zmax = min(zs), max(zs)
H = zmax - zmin
print("H=%.4f zmin=%.4f zmax=%.4f" % (H, zmin, zmax))

# 中轴
core = [p for p in pts if 0.45 * H < p.z < 0.72 * H and abs(p.x) < 0.1]
axis = sum(p.x for p in core) / len(core) if core else 0


def band(zlo_f, zhi_f, side=None, xmin=0.0):
    """某 z 带[比例]内，可选只看某侧、|x-轴|>xmin 的顶点。返回 (质心x, 质心z, n, x极值)"""
    sel = [p for p in pts if zlo_f * H < p.z < zhi_f * H]
    if side:
        sel = [p for p in sel if (p.x - axis) * side > 0]
    if xmin:
        sel = [p for p in sel if abs(p.x - axis) > xmin * H]
    if not sel:
        return None
    cx = sum(p.x for p in sel) / len(sel)
    cz = sum(p.z for p in sel) / len(sel)
    xs = [p.x for p in sel]
    return dict(cx=cx, cz=cz, n=len(sel), xmin=min(xs), xmax=max(xs))


def rep(name, r):
    if r is None:
        print("%-18s 空" % name)
    else:
        print("%-18s n=%5d cx=%+.4f cz=%.4f x=[%.4f,%.4f]" % (name, r["n"], r["cx"], r["cz"], r["xmin"], r["xmax"]))


print("=== 头/颈 (中线 |x|<0.06H) ===")
rep("头顶", band(0.93, 1.01, None, 0.0))
rep("头中", band(0.80, 0.93, None, 0.0))
rep("颈", band(0.72, 0.80, None, 0.0))

print("=== 手臂 (按侧, z带扫描) ===")
for side, tag in [(1, "L"), (-1, "R")]:
    rep("%s肩带0.74-0.82" % tag, band(0.74, 0.82, side, 0.05))
    rep("%s臂带0.80-0.90" % tag, band(0.80, 0.90, side, 0.10))
    rep("%s肘带" % tag, band(0.70, 0.80, side, 0.15))
    rep("%s腕带" % tag, band(0.58, 0.68, side, 0.20))
    rep("%s手尖带" % tag, band(0.45, 0.60, side, 0.25))

print("=== 躯干/腿 ===")
rep("肩线全0.74-0.80", band(0.74, 0.80, None, 0.0))
rep("胸0.60-0.72", band(0.60, 0.72, None, 0.0))
rep("腰0.50-0.60", band(0.50, 0.60, None, 0.0))
rep("骨盆0.42-0.52", band(0.42, 0.52, None, 0.0))
for side, tag in [(1, "L"), (-1, "R")]:
    rep("%s大腿0.30-0.45" % tag, band(0.30, 0.45, side, 0.02))
    rep("%s膝0.20-0.28" % tag, band(0.20, 0.28, side, 0.02))
    rep("%s踝0.02-0.08" % tag, band(0.02, 0.08, side, 0.0))
