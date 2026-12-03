"""朝武芳乃 v1 绑骨 v1b：两段式权重（meta AUTO 烘热 -> rigify_generate -> vg 改名 DEF）"""
import bpy, json, os, math, shutil
import numpy as np
from mathutils import Vector

ROOT = "D:/GameDev/sandbox/20261128-fangnai-rig"
ASSET = "D:/GameDev/assets-3d-model/朝武芳乃"
SRC = os.path.join(ASSET, "朝武芳乃-v1.obj")
OUT_BLEND = os.path.join(ROOT, "fangnai_rigged_v1b.blend")
OUT_GLB = os.path.join(ROOT, "fangnai_rigged_v1b.glb")
REPORT = os.path.join(ROOT, "rigging_report_v1b.json")

log = {"variant": "two-stage: metarig AUTO heat -> generate -> rename DEF", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw)
    log["steps"].append(rec)
    print(f"[FN] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

# 1. 导入（修 mtllib 引用）
fixed_obj = os.path.join(ROOT, "fangnai_v1_fixed.obj")
if not os.path.exists(fixed_obj):
    with open(SRC, encoding="utf-8", errors="replace") as f: obj_text = f.readlines()
    with open(fixed_obj, "w", encoding="utf-8") as f:
        for line in obj_text:
            f.write("mtllib 朝武芳乃-v1.mtl\n" if line.startswith("mtllib") else line)
if not os.path.exists(os.path.join(ROOT, "朝武芳乃-v1.mtl")):
    shutil.copy(os.path.join(ASSET, "朝武芳乃-v1.mtl"), os.path.join(ROOT, "朝武芳乃-v1.mtl"))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.obj_import(filepath=fixed_obj)
mesh = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = mesh; mesh.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

co = np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get('co', co)
co = co.reshape(-1,3)
w = np.array(mesh.matrix_world); co = (co @ w[:3,:3].T) + w[:3,3]
span_x = np.ptp(co[:,0]); span_y = np.ptp(co[:,1])
if span_y > span_x:  # 手臂沿 Y -> 绕 Z 转 90°
    mesh.rotation_euler[2] = math.radians(90)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    R = np.array([[0,-1,0],[1,0,0],[0,0,1]], dtype=float)
    co = co @ R.T
    step("rotated_arms_to_x", span_x_before=round(float(span_x),3))
height = co[:,2].max() - co[:,2].min()
step("import", verts=len(co), height=round(float(height),4))

# 2. 关节反推（T-pose：手臂水平沿 ±x，肩 z≈0.73）
arm_x = float(np.abs(co[:,0]).max())
arm_band = co[(np.abs(co[:,0])>0.10)&(co[:,2]>0.6)&(co[:,2]<0.8)]
sh_z = float(arm_band[:,2].mean())
sh_x, wr_x = 0.097, 0.28
el_x = (sh_x + wr_x)/2
shoulder_c = np.array([sh_x, 0, sh_z+0.01])
wrist_c = np.array([wr_x, 0, sh_z])
hand_c = np.array([arm_x, 0, sh_z])
step("joints", shoulder=[round(float(x),3) for x in shoulder_c],
     wrist=[round(float(x),3) for x in wrist_c], sh_z=round(sh_z,3))

# 3. metarig 缩放 + 逐骨摆位
bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object; arm.name = "Fangnai_Metarig"
meta_hi = max(b.head_local.z for b in arm.data.bones)
scale = height / meta_hi
arm.scale = (scale,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
def V(v, s): return Vector((s*v[0], v[1], v[2]))
TARGET = {
    'upper_arm.L': ((sh_x,0,sh_z+0.02),(el_x,0,sh_z)),
    'forearm.L':  ((el_x,0,sh_z),(wr_x,0,sh_z)),
    'hand.L':     ((wr_x,0,sh_z),(arm_x,0,sh_z)),
}
for side,s in (('L',1),('R',-1)):
    for key,(h,t) in TARGET.items():
        n = key.replace('.L', '.'+side)
        b = eb.get(n)
        if b:
            b.head = V(h, s); b.tail = V(t, s)
    for finger, xoff in [('thumb',-0.008),('f_index',0.0),('f_middle',0.006),('f_ring',0.012),('f_pinky',0.018)]:
        for seg in range(1,4):
            n = f'{finger}.{seg:02d}.{side}'
            b = eb.get(n)
            if b:
                x0 = wr_x + s*(0.012 + seg*0.012) + s*xoff
                z0 = sh_z - 0.005 - (seg-1)*0.004
                b.head = Vector((s*x0, 0.0, z0))
                b.tail = Vector((s*(x0+0.012), 0.0, z0))
bpy.ops.object.mode_set(mode='OBJECT')
arm.location.x = (co[:,0].min()+co[:,0].max())/2
arm.location.z = co[:,2].min()
bpy.context.view_layer.update()
step("metarig_fitted", scale=round(float(scale),4))

# 4. 两段式：先 AUTO 烘热权重到 metarig，再 generate
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO', keep_transform=True)
zero1 = sum(1 for v in mesh.data.vertices if not any(g.weight>0.001 for g in v.groups))
step("stage1_meta_heat", zero=zero1)

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name = "Fangnai_Rig_V1"
bpy.ops.object.mode_set(mode='OBJECT')
step("rigify_generate", bones=len(rig.data.bones), deform=sum(1 for b in rig.data.bones if b.use_deform))

# 5. vg 改名 meta -> DEF
bone_map = {}
for b in rig.data.bones:
    if b.use_deform and b.name.startswith("DEF-"):
        bone_map.setdefault(b.name[4:], b.name)
renamed = 0
for vg_name in list(mesh.vertex_groups.keys()):
    if vg_name in bone_map:
        mesh.vertex_groups[vg_name].name = bone_map[vg_name]
        renamed += 1
# 重挂 parent + modifier 到 rig
mesh.parent = rig
for m in mesh.modifiers:
    if m.type == 'ARMATURE': m.object = rig
bpy.context.view_layer.update()
# 归一化：裁到 ≤4 骨、权和 1.0
bpy.context.view_layer.objects.active = mesh
bpy.ops.object.select_all(action='DESELECT'); mesh.select_set(True)
for g in mesh.vertex_groups:
    bpy.ops.object.vertex_group_set_active(group=g.name)
    bpy.ops.object.vertex_group_clean(keep_single=True)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
zero = counts.count(0)
step("stage2_def_weights", renamed=renamed, unweighted=zero, max=max(counts),
     over4=sum(1 for c in counts if c>4))

# 6. 保存导出
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
step("export", glb_bytes=os.path.getsize(OUT_GLB))
with open(REPORT,"w",encoding="utf-8") as f: json.dump(log,f,ensure_ascii=False,indent=2)
print("FN_DONE " + json.dumps({"glb":OUT_GLB},ensure_ascii=False),flush=True)
