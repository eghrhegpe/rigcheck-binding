"""stageA_place.py v3 — 焊接导入校服3 + metarig 逐骨摆位

v1 教训：connected 链整体缩放把子骨重复变换 N 次 → 摆位全花。
v2 教训：data.bones 里 connect 子骨 head 存 (0,0,0)（depsgraph 才解析）——
        默认形态必须在 edit_bones 抓；默认臂向不能假设 ±X，要从 DEF 实测。
v3 做法：
  1) 抓全部默认坐标（edit_bones），use_connect 全断；
  2) 躯干/四肢显式绝对坐标（来自 measure_joints 实测）；
  3) 手指：默认相对掌根偏移 → 旋到「实测默认臂向 → 新臂向」→ S_F 缩放 → 锚腕；
  4) 面部：整簇绕自身中心缩放 K 平移到头心；
  5) 摆完在 edit 模式当场打印复核，再存盘。
跑法（cwd = 资产根）：
  blender -b --factory-startup -P 千恋万花-常陆茉子\\.work\\rig_v4\\stageA_place.py -- \
      --in 千恋万花-常陆茉子\\obj原始模型\\常陆茉子-校服3.obj --out <blend>

实测关节（身高 1.0m，+Z 上，+X 角色左，+Y 前）：
  踝 0.10 / 膝 0.42 / 髋 0.53 / 肩 0.755(x±0.085) / 肘(±0.175,0.64) / 腕(±0.265,0.545)
  指尖 ±0.305 z≈0.49 / 头 z[0.805,1.0]。5.2 metarig: neck/head = spine.004/005/006。
"""
import bpy
import math
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
IN = argv[argv.index("--in") + 1]
OUT = argv[argv.index("--out") + 1]
WELD = 0.0001

bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------- 1. 导入 + 焊接 + 转正 ----------
bpy.ops.wm.obj_import(filepath=IN)
mesh = bpy.context.selected_objects[0]
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
bpy.context.view_layer.objects.active = mesh
before = len(mesh.data.vertices)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=WELD)
bpy.ops.mesh.select_all(action="SELECT")
try:
    bpy.ops.mesh.normals_make_consistent(inside=False)
except Exception as e:
    print(f"[normals] skipped: {e}")
bpy.ops.object.mode_set(mode="OBJECT")
mesh.rotation_euler = (math.radians(90), 0, math.radians(90))
bpy.ops.object.transform_apply(rotation=True)
mesh.name = "Matsuri_Body"
zs = [(mesh.matrix_world @ v.co).z for v in mesh.data.vertices]
print(f"[weld] verts {before} -> {len(mesh.data.vertices)}  z[{min(zs):.3f},{max(zs):.3f}]")

# ---------- 2. metarig：抓默认，断连接 ----------
import addon_utils
addon_utils.enable("rigify", default_set=True, persistent=True)
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.object.armature_human_metarig_add()
meta = bpy.context.active_object
meta.name = "Matsuri_Metarig"

V = Vector
bpy.ops.object.mode_set(mode="EDIT")
eb = meta.data.edit_bones
DEF = {b.name: (b.head.copy(), b.tail.copy()) for b in eb}
# 默认 connect 模式必须原样保留：typed 根骨（spine.004/face/upper_arm/thigh/palm…）
# 默认就是断开的——连上会让父 rig 吞掉整条链（stageB 实测：spine.004 连回 spine.003
# → basic_spine 吃到 spine.006 → super_head 比对 spine.006.tail vs spine.004.head → disjoint）
CONN = {b.name: b.use_connect for b in eb}
for b in eb:
    b.use_connect = False
print(f"[metarig] bones={len(eb)}  disconnected  (conn pattern saved: {sum(CONN.values())})")

# ---------- 3. 显式摆位 ----------
SPINE = [
    ("spine",     (0.000, 0.020, 0.545), (0.000, 0.015, 0.585)),
    ("spine.001", (0.000, 0.015, 0.585), (0.000, 0.010, 0.625)),
    ("spine.002", (0.000, 0.010, 0.625), (0.000, 0.008, 0.665)),
    ("spine.003", (0.000, 0.008, 0.665), (0.000, 0.012, 0.705)),
    ("spine.004", (0.000, 0.012, 0.705), (0.000, 0.015, 0.745)),   # neck
    ("spine.005", (0.000, 0.015, 0.745), (0.000, 0.012, 0.785)),   # neck.001
    ("spine.006", (0.000, 0.012, 0.785), (0.000, 0.000, 0.990)),   # head
]
LIMBS = {
    "pelvis.L":  ((0.000, 0.020, 0.545), (0.060, 0.030, 0.500)),
    "pelvis.R":  ((0.000, 0.020, 0.545), (-0.060, 0.030, 0.500)),
    "thigh.L":   ((0.050, 0.000, 0.530), (0.050, -0.010, 0.420)),
    "shin.L":    ((0.050, -0.010, 0.420), (0.050, 0.000, 0.100)),
    "foot.L":    ((0.050, 0.000, 0.100), (0.050, 0.060, 0.020)),
    "toe.L":     ((0.050, 0.060, 0.020), (0.050, 0.095, 0.010)),
    "heel.02.L": ((0.020, -0.030, 0.000), (0.080, -0.030, 0.000)),
    "thigh.R":   ((-0.050, 0.000, 0.530), (-0.050, -0.010, 0.420)),
    "shin.R":    ((-0.050, -0.010, 0.420), (-0.050, 0.000, 0.100)),
    "foot.R":    ((-0.050, 0.000, 0.100), (-0.050, 0.060, 0.020)),
    "toe.R":     ((-0.050, 0.060, 0.020), (-0.050, 0.095, 0.010)),
    "heel.02.R": ((-0.080, -0.030, 0.000), (-0.020, -0.030, 0.000)),
    "shoulder.L": ((0.020, 0.010, 0.750), (0.080, 0.010, 0.760)),
    "upper_arm.L": ((0.085, 0.005, 0.755), (0.175, 0.000, 0.640)),
    "forearm.L":  ((0.175, 0.000, 0.640), (0.265, -0.005, 0.545)),
    "hand.L":     ((0.265, -0.005, 0.545), (0.285, -0.005, 0.520)),
    "shoulder.R": ((-0.020, 0.010, 0.750), (-0.080, 0.010, 0.760)),
    "upper_arm.R": ((-0.085, 0.005, 0.755), (-0.175, 0.000, 0.640)),
    "forearm.R":  ((-0.175, 0.000, 0.640), (-0.265, -0.005, 0.545)),
    "hand.R":     ((-0.265, -0.005, 0.545), (-0.285, -0.005, 0.520)),
    "breast.L":   ((0.055, 0.070, 0.690), (0.055, 0.070, 0.735)),
    "breast.R":   ((-0.055, 0.070, 0.690), (-0.055, 0.070, 0.735)),
}
PLACED = set()
for name, h, t in SPINE:
    b = eb.get(name)
    if b:
        b.head, b.tail = V(h), V(t)
        PLACED.add(name)
for name, (h, t) in LIMBS.items():
    b = eb.get(name)
    if b is None:
        print(f"[place] MISSING {name}")
        continue
    b.head, b.tail = V(h), V(t)
    PLACED.add(name)

# 3c. 手指：默认臂向（实测）→ 新臂向 的旋转；偏移量取默认相对 hand.head
S_F = 0.45
for side in ("L", "R"):
    dh, dt = DEF["upper_arm." + side]
    def_dir = (dt - dh).normalized()
    elbow, wrist = V(LIMBS["upper_arm." + side][1]), V(LIMBS["forearm." + side][1])
    new_dir = (wrist - elbow).normalized()
    rot = def_dir.rotation_difference(new_dir)
    dhh = DEF["hand." + side][0]
    n = 0
    for b in eb:
        nm = b.name
        if not (nm.startswith(("f_", "thumb.", "palm.")) and ("." + side) in nm):
            continue
        oh, ot = DEF[nm]
        b.head = wrist + rot @ ((oh - dhh) * S_F)
        b.tail = wrist + rot @ ((ot - dhh) * S_F)
        PLACED.add(nm)
        n += 1
    print(f"[fingers {side}] {n} bones  def_dir={def_dir} rot_to={new_dir}")

# 3d. 面部簇：默认 metarig 朝 -Y，网格朝 +Y —— 缩放 K 并翻转 Y，再锚到实测眼位
FACE_PREFIX = ("face", "nose", "lip", "jaw", "chin", "ear", "brow", "lid", "teeth",
               "tongue", "eye", "forehead", "cheek", "temple")
fdef = {k: v for k, v in DEF.items() if k.startswith(FACE_PREFIX)}
pts = [p for h, t in fdef.values() for p in (h, t)]
fc = sum(pts, V((0, 0, 0))) / len(pts)
eye_c = (DEF["eye.L"][0] + DEF["eye.R"][0]) * 0.5
K = 0.80
desired_eye = V((0, 0.050, 0.925))
def flip(p):   # 绕簇中心缩放 + 翻 Y
    d = (p - fc) * V((K, -K, K))
    return d
target = desired_eye - flip(eye_c)
for name, (oh, ot) in fdef.items():
    b = eb[name]
    b.head = target + flip(oh)
    b.tail = target + flip(ot)
    PLACED.add(name)
print(f"[face] {len(fdef)} bones K={K} flipped to +Y; eye -> ({b.head.x:+.3f},{b.head.y:+.3f},{b.head.z:+.3f}) anchor target=({target.x:+.3f},{target.y:+.3f},{target.z:+.3f})")

# 3e. 兜底：root 等未摆骨按 0.505（身高比）缩放
for b in eb:
    if b.name in PLACED:
        continue
    oh, ot = DEF[b.name]
    b.head = oh * 0.505
    b.tail = ot * 0.505
    print(f"[rest] {b.name}")

# 3f. 恢复 connect：断连只为摆位，rigify_generate 依赖连接链建 IK/FK
#     （stageB 实测教训：全断 → "list index out of range"；按距离重连 → typed 根骨
#     被吞进父 rig 链 → "Cannot connect chain - disjoint"）。
#     正确做法：原样恢复默认 CONN 模式（见上方 DEF/CONN 抓取处注释）。
n_conn = 0
for b in eb:
    if CONN.get(b.name):
        b.use_connect = True
        n_conn += 1
        if b.parent and (b.head - b.parent.tail).length > 1e-5:
            print(f"[connect] WARN {b.name} gap to parent tail = "
                  f"{(b.head - b.parent.tail).length:.5f}")
print(f"[connect] restored {n_conn} per default pattern")

# ---------- 4. edit 模式当场复核（object 模式 data.bones 对 connect 子骨不可信） ----------
def rd(name):
    b = eb.get(name)
    if b is None:
        return f"CHK {name} MISSING"
    return (f"CHK {name} h=({b.head.x:+.3f},{b.head.y:+.3f},{b.head.z:+.3f}) "
            f"t=({b.tail.x:+.3f},{b.tail.y:+.3f},{b.tail.z:+.3f})")
for n in ("spine", "spine.004", "spine.006", "thigh.L", "shin.L", "foot.L",
          "upper_arm.L", "forearm.L", "hand.L", "f_index.01.L", "f_index.03.L",
          "thumb.01.L", "face", "nose", "eye.L", "ear.L", "breast.L", "pelvis.L"):
    print(rd(n))

bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"[stageA] saved {OUT}")
