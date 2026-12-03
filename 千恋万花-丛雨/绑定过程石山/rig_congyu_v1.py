"""千恋万花-丛雨 v1 绑骨: Rigify metarig 链式摆位 (Blender 5.2) + 删 face 表情子树.

底模 congyu_welded.blend（和服4 焊 0.1mm，25,574 顶点 / 39 块）。姿态：T-pose 手臂沿 ±X，
**袖口垂手**（上臂在袖内水平，前臂/手从袖口垂下 z 0.40–0.55），脸朝 -Y，长发糊住躯干两侧。
landmark（prep + 逐段剖面实测，身高 1.0）：
  臂轴 z≈0.63；袖口 x≈0.125（肘）；手垂 x≈0.14 z≈0.50（腕）指尖 z≈0.40
  躯干半宽 ~0.07；腿轴 x≈±0.045；髋 z≈0.42 膝 z≈0.24 踝 z≈0.045
  颈 yw 骤降带 z≈0.72–0.80；头顶 0.9995
face 子树照小春结论删除（本件虽有五官几何，表情走后续贴图；face 骨 ±45° 只产生超线噪声）。
骨名事实：无 neck/head —— spine.004/005=颈、spine.006=头。connect 链 child.head=parent.tail。
"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector

# FACE_KEEP=1 → 保留 face 表情子树（丛雨有五官几何，与小春卡通头不同，先实测噪声再决定删不删）
FACE_KEEP = os.environ.get("FACE_KEEP", "0") == "1"

ROOT = "D:/GameDev/assets-3d-model/千恋万花-丛雨/.work"
SRC_BLEND = os.path.join(ROOT, "congyu_welded.blend")
_tag = "facekeep" if FACE_KEEP else "noface"
OUT_BLEND = os.path.join(ROOT, f"congyu_rigged_v1_{_tag}.blend")
OUT_GLB = os.path.join(ROOT, f"congyu_rigged_v1_{_tag}.glb")
REPORT = os.path.join(ROOT, f"rigging_report_v1_{_tag}.json")

log = {"variant": f"congyu v1 chain-walk metarig, face_keep={FACE_KEEP}, drooping-hand rig", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw)
    log["steps"].append(rec)
    print(f"[CG] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
mesh = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = mesh
co = np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get("co", co); co = co.reshape(-1,3)
height = float(co[:,2].max() - co[:,2].min())
step("import", verts=len(co), polys=len(mesh.data.polygons), height=round(height,4))

bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object; arm.name = "Congyu_Metarig"
scale = height / max(b.tail_local.z for b in arm.data.bones)
arm.scale = (scale,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
arm.location = (0, 0, 0)
bpy.context.view_layer.update()

bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
def descendants(root_name):
    out = []
    stack = [eb[root_name]]
    while stack:
        b = stack.pop()
        for c in b.children:
            if c.name not in [o.name for o in out]:
                out.append(c); stack.append(c)
    return out
face_tree = descendants("spine.006")
old_s006_head = eb["spine.006"].head.copy()
old_s2_tail = eb["spine.002"].tail.copy()
breast = [eb[n] for n in ("breast.L", "breast.R") if n in eb]

# --- 脊柱链：只改 z（y 曲线保持，connect 自动成立）
for n, (z0, z1) in [("spine", (0.42, 0.50)), ("spine.001", (0.50, 0.57)),
                    ("spine.002", (0.57, 0.63)), ("spine.003", (0.63, 0.70))]:
    b = eb[n]; b.head.z, b.tail.z = z0, z1
# --- 颈/头链：显式接链
eb["spine.004"].head = eb["spine.003"].tail.copy(); eb["spine.004"].tail.z = 0.75
eb["spine.005"].head = eb["spine.004"].tail.copy(); eb["spine.005"].tail.z = 0.80
eb["spine.006"].head = eb["spine.005"].tail.copy(); eb["spine.006"].tail.z = float(co[:,2].max())
if FACE_KEEP:
    # face 子树随 spine.006 head 刚性平移（edit_bone 不自动跟随父骨移动）
    d006 = eb["spine.006"].head - old_s006_head
    for b in face_tree:
        b.head += d006; b.tail += d006
else:
    for b in face_tree:
        eb.remove(b)
d_breast = eb["spine.002"].tail - old_s2_tail
for b in breast:
    b.head += d_breast; b.tail += d_breast

# --- 盆骨 + 腿链（腿轴 x≈±0.045）
for side, s in (("L", 1), ("R", -1)):
    hip   = Vector((s*0.045,  0.000, 0.42))
    knee  = Vector((s*0.045, -0.005, 0.24))
    ankle = Vector((s*0.045,  0.005, 0.045))
    p = eb[f"pelvis.{side}"]; p.head = eb["spine"].head.copy(); p.tail = p.head + Vector((s*0.055, -0.05, 0.075))
    t = eb[f"thigh.{side}"]; t.head = hip; t.tail = knee
    sh = eb[f"shin.{side}"]; sh.head = knee; sh.tail = ankle
    f = eb[f"foot.{side}"]; f.head = ankle; f.tail = Vector((s*0.045, -0.05, 0.02))
    toe = eb[f"toe.{side}"]; toe.head = f.tail; toe.tail = Vector((s*0.045, -0.09, 0.015))
    hl = eb[f"heel.02.{side}"]; hl.head = Vector((s*0.025, 0.04, 0.0)); hl.tail = Vector((s*0.065, 0.04, 0.0))

# --- 臂链：上臂水平在袖内 → 肘在袖口 → 前臂/手垂下
for side, s in (("L", 1), ("R", -1)):
    sho = eb[f"shoulder.{side}"]; sho.head = eb["spine.003"].tail.copy()
    sho.tail = Vector((s*0.065, -0.010, 0.645))
    ua = eb[f"upper_arm.{side}"]; ua.head = sho.tail
    ua.tail = Vector((s*0.125, 0.000, 0.630))          # 肘 = 袖口
    fa = eb[f"forearm.{side}"]; fa.head = ua.tail
    fa.tail = Vector((s*0.140, 0.000, 0.500))          # 腕 = 垂手处
    hd = eb[f"hand.{side}"]; hd.head = fa.tail; hd.tail = Vector((s*0.145, 0.000, 0.440))
    # 手指：垂手，指节沿 -Z 排（小几何，装饰性，heat 主要归 hand/forearm）
    FING = {"f_index": -0.010, "f_middle": -0.002, "f_ring": 0.006, "f_pinky": 0.014}
    for i, (fin, y) in enumerate(FING.items(), start=1):
        pm = eb.get(f"palm.0{i}.{side}")
        if pm: pm.head = Vector((s*0.143, y, 0.470)); pm.tail = Vector((s*0.145, y, 0.458))
        prev = pm.tail if pm else Vector((s*0.145, y, 0.458))
        for seg, zt in ((1, 0.448), (2, 0.436), (3, 0.424)):
            b = eb.get(f"{fin}.0{seg}.{side}")
            if b: b.head = prev; b.tail = Vector((s*0.146, y, zt)); prev = b.tail
    th = {"thumb.01": (0.140, -0.018, 0.470, 0.146, -0.024, 0.456),
          "thumb.02": (0.146, -0.024, 0.456, 0.150, -0.028, 0.442),
          "thumb.03": (0.150, -0.028, 0.442, 0.153, -0.030, 0.430)}
    for n, (x0, y0, z0, x1, y1, z1) in th.items():
        b = eb.get(f"{n}.{side}")
        if b: b.head = Vector((s*x0, y0, z0)); b.tail = Vector((s*x1, y1, z1))
bpy.ops.object.mode_set(mode="OBJECT")
arm.location.x = (co[:,0].min()+co[:,0].max())/2
bpy.context.view_layer.update()
step("metarig_fitted", scale=round(float(scale),4))

bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name = "Congyu_Rig_V1"
bpy.ops.object.mode_set(mode="OBJECT")
step("rigify_generate", bones=len(rig.data.bones),
     deform=sum(1 for b in rig.data.bones if b.use_deform))

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO", keep_transform=True)
bpy.context.view_layer.update()
counts = [sum(1 for g in v.groups if g.weight > 0.001) for v in mesh.data.vertices]
step("weight_stats", unweighted=counts.count(0), max=max(counts),
     over4=sum(1 for c in counts if c > 4))

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
step("export", glb_bytes=os.path.getsize(OUT_GLB))
with open(REPORT, "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=2)
print("CG_DONE", json.dumps({"glb": OUT_GLB, "blend": OUT_BLEND}, ensure_ascii=False), flush=True)
