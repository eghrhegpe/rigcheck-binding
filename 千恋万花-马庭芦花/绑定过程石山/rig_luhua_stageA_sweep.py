"""马庭芦花 v4 绑定 阶段A: 站立化 + 焊 + metarig 逐骨摆位(按 mesh landmark) + 叠加渲染目检.
用法: blender -b -P rig_luhua_stageA.py -- <src.obj> <outdir>
产出: stageA.blend, overlay_front.png, overlay_side.png, stageA_report.json
"""
import bpy, json, os, math, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUTDIR = argv[0], argv[1]
P_AZ = int(argv[2]) if len(argv) > 2 else 12      # 裙链方位数
P_ZL = int(argv[3]) if len(argv) > 3 else 5       # 裙链层数
P_HSEG = int(argv[4]) if len(argv) > 4 else 5     # 发链节点数(段数+1)
P_SSEG = int(argv[5]) if len(argv) > 5 else 3     # 袖链层数
os.makedirs(OUTDIR, exist_ok=True)
BLEND = os.path.join(OUTDIR, "stageA.blend")
log = {"sweep": {"az": P_AZ, "zl": P_ZL, "hseg": P_HSEG, "sseg": P_SSEG}}

def step(name, **kw):
    log[name] = kw
    print(f"[LU] {name}: {json.dumps(kw, ensure_ascii=False)}", flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
mesh = bpy.context.object

# --- 站立化: 原始 Y-up (身高沿 +Y) → Z-up ---
mesh.rotation_euler = (math.radians(90), 0, math.radians(-90))  # 站立 + 面向 -Y
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

# --- 焊 0.1mm + 重算法线 + 删退化几何 ---
# 注意: 零面积面会让 bone heat 整体求解失败(实测 v4 8 个零面积面 → 27393 顶点全零权重)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
import bmesh as _bm2
_bmmod = _bm2.new(); _bmmod.from_mesh(mesh.data)
kill_f = [f for f in _bmmod.faces if f.calc_area() < 1e-9]
_bm2.ops.delete(_bmmod, geom=kill_f, context='FACES_ONLY')
kill_e = [e for e in _bmmod.edges if e.calc_length() < 1e-9]
_bm2.ops.delete(_bmmod, geom=kill_e, context='EDGES')
_bmmod.to_mesh(mesh.data); _bmmod.free()
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
step("weld", verts=len(mesh.data.vertices), polys=len(mesh.data.polygons))

me = mesh.data
vs = me.vertices
zs = sorted(v.co.z for v in vs)
ZMIN, ZMAX = zs[0], zs[-1]
H = ZMAX - ZMIN
XMAX = max(abs(v.co.x) for v in vs)
step("bbox", zmin=round(ZMIN, 4), zmax=round(ZMAX, 4), h=round(H, 4), xmax=round(XMAX, 4))

# 面向判定: 鼻尖/脸在 y- 或 y+ — 用头部高度层 (z>0.85H) 的 y 质心偏移判断不可靠(发型对称),
# 直接渲一张看。先假设面朝 -Y。

# --- 手指尖 landmark: |x| 极值簇 ---
TIP_EPS = 0.02
# 袖口/手尖: 宽度沿 x; 袖最宽在 0.6-0.65H, 限 z<0.7H 取极值簇
tipR = [v.co for v in vs if v.co.x < -XMAX + TIP_EPS and v.co.z < ZMIN + 0.7 * H]  # R = -x
tipL = [v.co for v in vs if v.co.x > XMAX - TIP_EPS and v.co.z < ZMIN + 0.7 * H]   # L = +x
def avg(cs, k): return sum(c[k] for c in cs) / len(cs)
H_R = Vector((avg(tipR, 0), avg(tipR, 1), avg(tipR, 2)))
H_L = Vector((avg(tipL, 0), avg(tipL, 1), avg(tipL, 2)))
step("tips", R=[round(c, 3) for c in H_R], L=[round(c, 3) for c in H_L],
     nR=len(tipR), nL=len(tipL))

# --- metarig ---
bpy.ops.preferences.addon_enable(module='rigify')
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object
# 整体缩放到身高 (metarig 原生约 1.7m 站姿)
arm.scale = (H / 1.7,) * 3  # 粗略, 下面按 landmark 再校
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
# 底部对齐: metarig 脚底在 z=0 附近, mesh 脚底 ZMIN(可能是负值? 不, 站立化后 z 从 0 起)
bpy.ops.object.mode_set(mode='OBJECT')

# metarig 实际包围盒
def arm_extent(arm):
    zs = [b.head.z for b in arm.data.bones] + [b.tail.z for b in arm.data.bones]
    return min(zs), max(zs)
z0, z1 = arm_extent(arm)
k = H / (z1 - z0)
arm.scale = (k,) * 3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
z0, z1 = arm_extent(arm)
# 平移对齐脚底
off = Vector((0, 0, ZMIN - z0))
bpy.ops.object.mode_set(mode='EDIT')
for b in arm.data.edit_bones:
    b.head += off; b.tail += off
bpy.ops.object.mode_set(mode='OBJECT')
step("metarig_fit", k=round(k, 4), off=round(off.z, 4))

# --- 逐骨摆位: 手臂链绕肩点旋转匹配 A-pose ---
# 肩点: 取 z ∈ [0.78, 0.86]H 层、|x| ∈ [0.03, 0.5]*XMAX 的顶点质心 (袖山内侧)
def shoulder_pt(side):
    cs = [v.co for v in vs
          if 0.76 * H + ZMIN < v.co.z < 0.86 * H + ZMIN
          and 0.03 < abs(v.co.x) < 0.5 * XMAX and v.co.x * side > 0]
    if not cs:
        return Vector((side * 0.06, 0.0, ZMIN + 0.81 * H))  # 兜底
    return Vector((avg(cs, 0), avg(cs, 1), avg(cs, 2)))
# 面向 -Y 时角色左手在 +X, 右手在 -X
S_R = shoulder_pt(-1)
S_L = shoulder_pt(+1)
step("shoulders", R=[round(c, 3) for c in S_R], L=[round(c, 3) for c in S_L])

# 手臂方向角: 肩→手尖, 相对水平的下压角
def arm_angle(S, Hh):
    d = Hh - S
    return math.atan2(-d.z, abs(d.x))  # >0 = 向下压
ang_R = arm_angle(S_R, H_R)
ang_L = arm_angle(S_L, H_L)
step("arm_angles_deg", R=round(math.degrees(ang_R), 1), L=round(math.degrees(ang_L), 1))

# metarig 肩点实际位置 (用于旋转中心) — 改 edit_bones
bpy.ops.object.mode_set(mode='EDIT')
mb = arm.data.edit_bones
def metarig_shoulder(side):
    return mb[f"upper_arm.{side}"].head.copy()
MS_R, MS_L = metarig_shoulder("R"), metarig_shoulder("L")

# 肩骨对位: 把 upper_arm head 平移到 S, 再整链绕 S 绕 Y 轴转角
# metarig R 臂沿 -X 伸, L 臂沿 +X 伸
# 旋转角: R 侧 (+θ绕Y 使 -X 向量向下? 对 -X 向量: z' = +x sinθ → x=-1 → z'=-sinθ 向下) → 用 +ang
# L 侧 -X? L 沿 +X: z' = -x sinθ → θ>0 向下 → 用 +ang
ROT = Matrix.Rotation(0, 4, 'Y')  # placeholder
def pose_arm(side, S_target, ang, tip_target):
    prefix_ends = ("upper_arm.", "forearm.", "hand.", "f_index.", "f_middle.",
                   "f_pinky.", "f_ring.", "thumb.", "palm.")
    S0 = metarig_shoulder(side)
    # metarig 手臂自带 ~32° 下斜, 只转差角
    tip0 = mb[f"hand.{side}"].tail.copy()
    cur = math.atan2(S0.z - tip0.z, abs(tip0.x - S0.x))
    d = ang - cur
    rot = Matrix.Rotation(-d if side == "R" else d, 4, 'Y')
    # 整链缩放: 指尖落到袖口角 (和服袖比 metarig 手臂短)
    tip1 = rot @ (tip0 - S0) + S0
    f = (tip_target - S_target).length / max((tip1 - S_target).length, 1e-6)
    step(f"arm_fit_{side}", shrink=round(f, 3), S0=[round(c, 3) for c in S0],
         tip0=[round(c, 3) for c in tip0], cur_deg=round(math.degrees(cur), 1),
         d_deg=round(math.degrees(d), 1))
    # 先快照原始坐标再统一赋值: 连接链会在赋值中途拖拽子骨 head, 直接循环会双重映射
    names = [b.name for b in mb
             if b.name.endswith("." + side) and b.name.startswith(prefix_ends)]
    snap = {n: (mb[n].head.copy(), mb[n].tail.copy()) for n in names}
    for n in names:
        h0, t0 = snap[n]
        mb[n].head = f * (rot @ (h0 - S0)) + S_target
        mb[n].tail = f * (rot @ (t0 - S0)) + S_target
    sh = mb.get(f"shoulder.{side}")
    if sh:
        h0, t0 = sh.head.copy(), sh.tail.copy()
        sh.tail = f * (rot @ (t0 - S0)) + S_target
        sh.head = f * (rot @ (h0 - S0)) + S_target
pose_arm("R", S_R, ang_R, H_R)
pose_arm("L", S_L, ang_L, H_L)
step("arm_posed")

# --- 二级骨链: 裙摆 / 双马尾 / 袖 (heat 需要正确选项, 参 matsuri 结论) ---
import numpy as _np
P = _np.array([[v.co.x, v.co.y, v.co.z] for v in vs])
R2D = _np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2)
AZ = _np.arctan2(P[:, 1], P[:, 0])

CHAIN_NAMES = []

def add_chain(name, pts, parent):
    """pts: 骨节点列表(世界坐标), 生成 name_S0..S{k-1} 链, use_deform."""
    b = mb.new(name + "_S0")
    b.head = Vector(pts[0]); b.tail = Vector(pts[1])
    b.parent = mb[parent] if parent else None
    b.use_connect = False
    b.use_deform = True
    out = [b.name]
    CHAIN_NAMES.append(b.name)
    for i in range(1, len(pts) - 1):
        b = mb.new(f"{name}_S{i}")
        b.head = Vector(pts[i]); b.tail = Vector(pts[i + 1])
        b.parent = mb[out[-1]]
        b.use_connect = False
        b.use_deform = True
        out.append(b.name)
        CHAIN_NAMES.append(b.name)
    return out

# 1) 裙摆: 12 方位 × 4 段, 沿裙外表面 (z 0.14-0.52H, 半径>0.09 的壳)
skirt_sel = (P[:, 2] > ZMIN + 0.13 * H) & (P[:, 2] < ZMIN + 0.55 * H) & (R2D > 0.09)
chains_skirt = []
NB_AZ, NB_Z = P_AZ, P_ZL
for a in range(NB_AZ):
    pts = []
    for s in range(NB_Z):
        lo = ZMIN + (0.13 + (0.55 - 0.13) * s / NB_Z) * H
        hi = ZMIN + (0.13 + (0.55 - 0.13) * (s + 1) / NB_Z) * H
        az_lo, az_hi = -math.pi + a * 2 * math.pi / NB_AZ, -math.pi + (a + 1) * 2 * math.pi / NB_AZ
        sel = skirt_sel & (P[:, 2] >= lo) & (P[:, 2] < hi) & (AZ >= az_lo) & (AZ < az_hi)
        if not sel.any():
            continue
        idx = _np.where(sel)[0]
        j = idx[_np.argmax(R2D[idx])]  # 取最外表面点
        pts.append(Vector(P[j]))
    if len(pts) >= 3:
        chains_skirt.append(add_chain(f"skirt_C{a}", pts, "spine.001"))
step("skirt_chains", n=len(chains_skirt))

# 2) 双马尾/长发: 大孤岛 (z>0.45H) 沿主轴 4 段, 根骨 head
import bmesh as _bmm
_bmod = _bmm.new(); _bmod.from_mesh(me)
seen = set(); comps = []
for v in _bmod.verts:
    if v.index in seen:
        continue
    stack = [v]; grp = []
    while stack:
        w = stack.pop()
        if w.index in seen:
            continue
        seen.add(w.index); grp.append(w.index)
        for e in w.link_edges:
            o = e.other_vert(w)
            if o.index not in seen:
                stack.append(o)
    comps.append(grp)
_bmod.free()
comps.sort(key=len, reverse=True)
main_n = len(comps[0])
hair_added = 0
for grp in comps[1:]:
    if len(grp) < 300:
        continue
    gp = P[grp]
    if gp[:, 2].mean() < ZMIN + 0.55 * H:  # 只处理头部区域的孤岛(马尾/发冠)
        continue
    c = gp.mean(axis=0)
    d = gp - c
    w, vv = _np.linalg.eigh(d.T @ d)
    ax = vv[:, _np.argmax(w)]
    if ax[2] < 0:
        ax = -ax
    t = d @ ax
    order = _np.argsort(t)
    k = len(grp) // P_HSEG
    pts = [Vector(gp[order[int(k * i)]]) for i in range(P_HSEG - 1)] + [Vector(gp[order[-1]])]
    add_chain(f"hair_I{hair_added}", pts, "spine.005")
    hair_added += 1
step("hair_chains", n=hair_added, main_island=main_n)

# 3) 袖链: 每侧 1 条沿袖外表面 3 段 (z 0.18-0.75H, 半径>0.12), 根骨 upper_arm
sleeve_added = 0
for side, sx in (("L", +1), ("R", -1)):
    pts = []
    for s in range(P_SSEG):
        lo = ZMIN + (0.18 + (0.75 - 0.18) * s / P_SSEG) * H
        hi = ZMIN + (0.18 + (0.75 - 0.18) * (s + 1) / P_SSEG) * H
        sel = (P[:, 2] >= lo) & (P[:, 2] < hi) & (P[:, 0] * sx > 0.12)
        if not sel.any():
            continue
        idx = _np.where(sel)[0]
        j = idx[_np.argmax(_np.abs(P[idx, 0]))]
        pts.append(Vector(P[j]))
    if len(pts) >= P_SSEG:
        add_chain(f"sleeve_{side}", pts, f"upper_arm.{side}")
        sleeve_added += 1
step("sleeve_chains", n=sleeve_added)

def _peek(tag):
    b = arm.data.edit_bones.get("upper_arm.L")
    print(f"[PEEK:{tag}] ua.L head={tuple(round(c,3) for c in b.head)} tail={tuple(round(c,3) for c in b.tail)}",
          flush=True)
_peek("edit")
bpy.ops.object.mode_set(mode='OBJECT')  # 退出 EDIT (pose_arm 用 edit_bones)
for _n in CHAIN_NAMES:
    arm.pose.bones[_n].rigify_type = "basic.raw_copy"
step("rigify_types", n=len(CHAIN_NAMES))
print(f"[PEEK:obj] ua.L bone tail={tuple(round(c,3) for c in arm.data.bones['upper_arm.L'].tail_local)}",
      f"arm.matrix_world={list(arm.matrix_world)}", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)

# --- 叠加渲染 (实体+骨架 front/side) ---
scene = bpy.context.scene
cam_d = scene.camera and None
# 建相机
cam_data = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
light_data = bpy.data.lights.new("L", 'SUN'); light = bpy.data.objects.new("L", light_data)
scene.collection.objects.link(light); light.rotation_euler = (math.radians(60), 0, math.radians(30))
scene.world = bpy.data.worlds.new("W")
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'

cx = (min(v.co.x for v in vs) + max(v.co.x for v in vs)) / 2
def shoot(name, loc, rot):
    cam.location = loc; cam.rotation_euler = rot
    cam_data.lens = 50
    scene.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)

# --- 骨可视化: 圆柱代替骨 (正式 render 不显示 armature) ---
cyl_mesh = bpy.data.meshes.new("cyl")
import bmesh as _bm
_bmmod = _bm.new()
_bm.ops.create_cone(_bmmod, cap_ends=True, cap_tris=False, segments=6, radius1=0.006, radius2=0.003, depth=1.0)
_bmmod.to_mesh(cyl_mesh); _bmmod.free()
from mathutils import Quaternion
for b in arm.data.bones:
    d = b.tail_local - b.head_local
    L = d.length
    if L < 1e-5:
        continue
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    ob = bpy.data.objects.new("bv_" + b.name, cyl_mesh)
    ob.matrix_world = Matrix.LocRotScale(b.head_local, q, Vector((1, 1, L)))
    scene.collection.objects.link(ob)

def shoot(name, loc, rot, scale):
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = scale
    cam.location = loc; cam.rotation_euler = rot
    scene.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)

shoot("overlay_front.png", (cx, -1.2, H * 0.5 + ZMIN), (math.radians(90), 0, 0), 1.25)
shoot("overlay_side.png", (XMAX * 1.6, 0, H * 0.5 + ZMIN), (math.radians(90), 0, math.radians(90)), 0.7)

with open(os.path.join(OUTDIR, "stageA_report.json"), "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=1)
print("STAGEA_DONE", flush=True)
