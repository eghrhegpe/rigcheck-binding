"""芳乃 sym 线：把 metarig 的腿骨重摆到**网格真实腿路径**上（2026-11-29）。

问题（docs/125 §四 L3b 附带结论 3 + 本轮取证）：
  ARP 检测的腿关节 + 「镜像修补」把两条腿链摆成了互相跨中线的样子，
  而网格是**动态站姿**（两腿都在身体中线 +X 一侧，x≈+0.012 与 +0.105），
  于是骨不在腿上、权重也错配（thigh.R 绑裙摆、foot.R 绑另一条腿的鞋）。

做法：
  1. 从 metarig 自带的网格量两条腿的路径（髋/膝/踝/脚跟/脚尖）；
  2. 按量到的路径重摆 thigh/shin/foot/toe/heel 四段，保持链条首尾相连；
  3. **不碰手臂/躯干/手指**（那些骨与网格是对得上的，2mm 级）。

命名约定沿用本骨架现状：`.L` = 横向 +X 那一侧（与手臂/胸一致）。
--dry（默认）只打印方案不落盘；--apply 才写 stageA_sym_legs.blend。
"""
import bpy
import sys
import json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APPLY = "--apply" in argv
src = argv[0]
out = argv[1] if len(argv) > 1 else ""

bpy.ops.wm.open_mainfile(filepath=src)
meta = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
mesh = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
mw = mesh.matrix_world
pts = [mw @ v.co for v in mesh.data.vertices]
print("MESH", mesh.name, len(pts))
print("BBOX x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]" % (
    min(p.x for p in pts), max(p.x for p in pts),
    min(p.y for p in pts), max(p.y for p in pts),
    min(p.z for p in pts), max(p.z for p in pts)))

# ---------- 1) 分出两条腿 ----------
ank = [p for p in pts if p.z < 0.12]
xs = sorted(p.x for p in ank)
c = [xs[0], xs[-1]]
for _ in range(40):
    g0 = [p for p in ank if abs(p.x - c[0]) <= abs(p.x - c[1])]
    g1 = [p for p in ank if abs(p.x - c[0]) > abs(p.x - c[1])]
    if not g0 or not g1:
        break
    c = [sum(p.x for p in g0) / len(g0), sum(p.x for p in g1) / len(g1)]
legs = []
for i in (0, 1):
    cx = c[i]
    lg = [p for p in ank if abs(p.x - cx) <= abs(p.x - c[0]) + abs(p.x - c[1]) and
          ((abs(p.x - c[0]) <= abs(p.x - c[1])) == (i == 0))]
    legs.append((cx, lg))
legs.sort(key=lambda t: t[0])   # legs[0]=靠中线那条, legs[1]=外侧那条


def band_center(cx, z0, z1):
    sub = [p for p in pts if z0 <= p.z < z1 and abs(p.x - cx) < 0.05]
    if not sub:
        return None
    sub.sort(key=lambda p: abs(p.x - cx))
    sub = sub[:max(1, len(sub) // 2)]
    n = len(sub)
    return Vector((sum(p.x for p in sub) / n, sum(p.y for p in sub) / n, sum(p.z for p in sub) / n))


paths = {}
for idx, (cx, lg) in enumerate(legs):
    d = {}
    for tag, z0, z1 in (("knee", 0.24, 0.32), ("ankle", 0.06, 0.12)):
        d[tag] = band_center(cx, z0, z1)
    # 脚跟：最低且最靠后；脚尖：最靠前且低
    low = [p for p in lg if p.z < 0.06]
    d["heel"] = min(low, key=lambda p: (p.y, p.z)) if low else None
    d["toe"] = max(low, key=lambda p: p.y) if low else None
    paths[idx] = d
    print(f"leg{idx} cx={cx:+.4f}  knee={d['knee']}  ankle={d['ankle']}  "
          f"heel={d['heel']}  toe={d['toe']}")

# ---------- 2) 目标骨位（leg0=内侧→.R, leg1=外侧→.L） ----------
def side_plan(cx, knee, ankle, heel, toe, hip_x, hip_y, hip_z):
    """给定一条腿的量测值，算出 thigh/shin/foot/toe/heel 五根骨的首尾。"""
    # 大腿：髋 → 膝。髋在裙里看不见，用「膝→踝」直线外推到髋高（z=hip_z），
    # 再把 y 夹回身体轴、x 夹到 ±0.07（外推对 y 极敏感，不能直接用）。
    d = ankle - knee
    t = (hip_z - knee.z) / d.z
    xh = knee.x + d.x * t
    head = Vector((max(-0.07, min(0.07, xh)), hip_y, hip_z))
    return {
        "thigh": (head, knee),
        "shin": (knee, ankle),
        "foot": (ankle, Vector((toe.x, toe.y - 0.02, max(0.004, toe.z - 0.004)))),
        "toe": (Vector((toe.x, toe.y - 0.02, max(0.004, toe.z - 0.004))),
                Vector((toe.x, toe.y + 0.03, max(0.0, toe.z - 0.012)))),
        "heel": (ankle, Vector((heel.x, heel.y, max(0.002, heel.z)))),
    }


pelvis = meta.data.bones.get("pelvis.L")
hip_z = 0.5810
hip_y = -0.0008
plans = {}
# 外侧那条（x 大）= .L；内侧那条 = .R
plans["L"] = side_plan(paths[1]["knee"].x if False else legs[1][0],
                       paths[1]["knee"], paths[1]["ankle"], paths[1]["heel"], paths[1]["toe"],
                       0.0, hip_y, hip_z)
plans["R"] = side_plan(legs[0][0],
                       paths[0]["knee"], paths[0]["ankle"], paths[0]["heel"], paths[0]["toe"],
                       0.0, hip_y, hip_z)

print("\n=== 目标骨位 ===")
for s in ("L", "R"):
    print(f"--- .{s} ---")
    for bn in ("thigh", "shin", "foot", "toe", "heel"):
        h, t = plans[s][bn]
        old = meta.data.bones.get(f"{bn}.{s}")
        oldtxt = ""
        if old:
            oldtxt = "  [旧 head(%.4f,%.4f,%.4f) tail(%.4f,%.4f,%.4f)]" % (
                old.head_local.x, old.head_local.y, old.head_local.z,
                old.tail_local.x, old.tail_local.y, old.tail_local.z)
        print(f"  {bn}.{s}: head=({h.x:+.4f},{h.y:+.4f},{h.z:+.4f}) tail=({t.x:+.4f},{t.y:+.4f},{t.z:+.4f}){oldtxt}")

if not APPLY:
    print("\n(dry run，未落盘；加 --apply 才写文件)")
    raise SystemExit(0)

# ---------- 3) 应用到 metarig（保持链条相连） ----------
bpy.context.view_layer.objects.active = meta
bpy.ops.object.mode_set(mode="EDIT")
mb = meta.data.edit_bones
for s in ("L", "R"):
    for bn in ("thigh", "shin", "foot", "toe"):
        eb = mb.get(f"{bn}.{s}")
        if eb is None:
            print("MISSING", bn, s)
            continue
        h, t = plans[s][bn]
        eb.head = Vector(h)
        eb.tail = Vector(t)
        eb.roll = 0.0
    # heel.02 在 Rigify human 里是脚跟的一小段，跟随脚踝
    hb = mb.get(f"heel.02.{s}")
    if hb is not None:
        h, t = plans[s]["heel"]
        hb.head = Vector(h)
        hb.tail = Vector(t)
bpy.ops.object.mode_set(mode="OBJECT")
print("APPLIED")

if out:
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("SAVED", out)
