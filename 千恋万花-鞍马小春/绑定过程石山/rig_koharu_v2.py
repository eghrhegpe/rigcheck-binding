"""鞍马小春 v2 绑骨: Rigify metarig 逐骨摆位 (Blender 5.2 human metarig) + 删 face 表情骨链.
v2 相对 v1: 卡通头无五官几何, 删除 metarig 的 face 子树, 头部只留 spine.006(DEF-head),
            去掉 v1 里 134 姿态/12016 超线边的表情骨噪声 (茉子对照 face 仅 11 边).
骨名事实: 无 neck/head 骨 —— spine.004/005=颈, spine.006=头, face 为 spine.006 子链.
链式摆位: connect 骨 child.head = parent.tail, 手指子树刚性平移, 保证不断链.
实测 landmark (prep_koharu + arm_profile):
  身高 1.1703, T-pose 手臂沿 ±X, 脸朝 -Y
  肩(0.095,-0.010,0.845) 肘 x0.155 腕 x0.290 手套指尖 x0.3465 (无指几何)
  胯 z0.47 腰 0.56 胸 0.76 颈底 0.86 头顶 1.17 | 膝 z0.27 踝 z0.06
"""
import bpy, json, os
import numpy as np
from mathutils import Vector

ROOT = "D:/GameDev/assets-3d-model/千恋万花-鞍马小春/.work"
SRC_BLEND = os.path.join(ROOT, "koharu_welded.blend")
OUT_BLEND = os.path.join(ROOT, "koharu_rigged_v2.blend")
OUT_GLB = os.path.join(ROOT, "koharu_rigged_v2.glb")
REPORT = os.path.join(ROOT, "rigging_report_v2.json")

log = {"variant": "koharu v2 chain-walk metarig, face subtree removed", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw)
    log["steps"].append(rec)
    print(f"[KH] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

# 1. 打开焊好的网格
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
mesh = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = mesh
co = np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get("co", co); co = co.reshape(-1,3)
height = float(co[:,2].max() - co[:,2].min())
step("import", verts=len(co), polys=len(mesh.data.polygons), height=round(height,4))

# 2. metarig 按头顶缩放 (spine.006 tail=1.98 为头顶)
bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object; arm.name = "Koharu_Metarig"
scale = height / max(b.tail_local.z for b in arm.data.bones)
arm.scale = (scale,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
arm.location = (0, 0, 0)
bpy.context.view_layer.update()

# 3. 逐骨摆位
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
face_tree = descendants("spine.006")          # face 全子树 → v2 删除
old_s2_tail = eb["spine.002"].tail.copy()
breast = [eb[n] for n in ("breast.L", "breast.R") if n in eb]

# --- 躯干脊柱: 只改 z (y 曲线保持, connect 自动成立)
for n, (z0, z1) in [("spine", (0.47, 0.56)), ("spine.001", (0.56, 0.66)),
                    ("spine.002", (0.66, 0.76)), ("spine.003", (0.76, 0.86))]:
    b = eb[n]; b.head.z, b.tail.z = z0, z1
# --- 颈/头链: 显式接链
eb["spine.004"].head = eb["spine.003"].tail.copy(); eb["spine.004"].tail.z = 0.89
eb["spine.005"].head = eb["spine.004"].tail.copy(); eb["spine.005"].tail.z = 0.915
eb["spine.006"].head = eb["spine.005"].tail.copy(); eb["spine.006"].tail.z = float(co[:,2].max())
for b in face_tree:            # v2: 删除表情子树 (head/teeth/tongue/eye/...)
    eb.remove(b)
d_breast = eb["spine.002"].tail - old_s2_tail
for b in breast:
    b.head += d_breast; b.tail += d_breast

# --- 盆骨 + 腿链
for side, s in (("L", 1), ("R", -1)):
    hip   = Vector((s*0.050,  0.012, 0.47))
    knee  = Vector((s*0.052, -0.005, 0.27))
    ankle = Vector((s*0.052,  0.012, 0.06))
    p = eb[f"pelvis.{side}"]; p.head = eb["spine"].head.copy(); p.tail = p.head + Vector((s*0.0657, -0.059, 0.0845))
    t = eb[f"thigh.{side}"]; t.head = hip; t.tail = knee
    sh = eb[f"shin.{side}"]; sh.head = knee; sh.tail = ankle
    f = eb[f"foot.{side}"]; f.head = ankle; f.tail = Vector((s*0.052, -0.05, 0.02))
    toe = eb[f"toe.{side}"]; toe.head = f.tail; toe.tail = Vector((s*0.052, -0.095, 0.017))
    hl = eb[f"heel.02.{side}"]; hl.head = Vector((s*0.032, 0.042, 0.0)); hl.tail = Vector((s*0.072, 0.042, 0.0))

# --- 臂链
SHOULDER = Vector((0.095, -0.010, 0.845)); ELBOW = Vector((0.155, -0.005, 0.841))
WRIST = Vector((0.290, -0.005, 0.839))
for side, s in (("L", 1), ("R", -1)):
    sho = eb[f"shoulder.{side}"]; sho.head = eb["spine.003"].tail.copy(); sho.tail = Vector((s*SHOULDER.x, SHOULDER.y, SHOULDER.z))
    ua = eb[f"upper_arm.{side}"]; ua.head = sho.tail; ua.tail = Vector((s*ELBOW.x, ELBOW.y, ELBOW.z))
    fa = eb[f"forearm.{side}"]; fa.head = ua.tail; fa.tail = Vector((s*WRIST.x, WRIST.y, WRIST.z))
    hd = eb[f"hand.{side}"]; hd.head = fa.tail; hd.tail = Vector((s*0.320, WRIST.y, WRIST.z))
    # 手指链: 手套 stub 内手工排 (无指几何, 装饰性)
    FING = {"f_index": -0.012, "f_middle": -0.001, "f_ring": 0.010, "f_pinky": 0.020}
    for i, (fin, y) in enumerate(FING.items(), start=1):
        pm = eb.get(f"palm.0{i}.{side}")
        if pm: pm.head = Vector((s*0.294, y, 0.838)); pm.tail = Vector((s*0.303, y, 0.838))
        prev = pm.tail if pm else Vector((s*0.303, y, 0.838))
        for seg, xt in ((1, 0.315), (2, 0.325), (3, 0.334)):
            b = eb.get(f"{fin}.0{seg}.{side}")
            if b: b.head = prev; b.tail = Vector((s*xt, y, 0.838 - 0.001*seg)); prev = b.tail
    th = {"thumb.01": (0.298, -0.022, 0.830, 0.308, -0.027, 0.826),
          "thumb.02": (0.308, -0.027, 0.826, 0.318, -0.030, 0.823),
          "thumb.03": (0.318, -0.030, 0.823, 0.326, -0.032, 0.821)}
    for n, (x0, y0, z0, x1, y1, z1) in th.items():
        b = eb.get(f"{n}.{side}")
        if b: b.head = Vector((s*x0, y0, z0)); b.tail = Vector((s*x1, y1, z1))
bpy.ops.object.mode_set(mode="OBJECT")
arm.location.x = (co[:,0].min()+co[:,0].max())/2
bpy.context.view_layer.update()
step("metarig_fitted", scale=round(float(scale),4))

# 4. Generate rig + 自动骨热
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name = "Koharu_Rig_V1"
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

# 5. 保存 + 导出 GLB (DEF 骨, 4 影响)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
step("export", glb_bytes=os.path.getsize(OUT_GLB))
with open(REPORT, "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=2)
print("KH_DONE", json.dumps({"glb": OUT_GLB, "blend": OUT_BLEND}, ensure_ascii=False), flush=True)
