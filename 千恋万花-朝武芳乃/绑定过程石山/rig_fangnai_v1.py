"""朝武芳乃 v1 绑骨：Rigify metarig 逐骨摆位。
输入：朝武芳乃-v1.obj（28,365 面，T-pose，手臂沿 OBJ z 轴展开，身高 1.0m）
手法照抄 matsuri_rigify_trial_2026-11-27.md v3：按顶点分布反推关节，逐骨摆位。
"""
import bpy, json, os, math
import numpy as np
from mathutils import Vector

ROOT = "D:/GameDev/sandbox/20261128-fangnai-rig"
ASSET = "D:/GameDev/assets-3d-model/朝武芳乃"
SRC = os.path.join(ASSET, "朝武芳乃-v1.obj")
OUT_BLEND = os.path.join(ROOT, "fangnai_rigged_v1.blend")
OUT_GLB = os.path.join(ROOT, "fangnai_rigged_v1.glb")
REPORT = os.path.join(ROOT, "rigging_report_v1.json")

log = {"variant": "joint-fitted metarig, obj z-up arms -> rotate -90 X", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw)
    log["steps"].append(rec)
    print(f"[FN] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

# 1. 导入 OBJ + 合并点（改名后 mtllib 指向旧名，重写成随行 mtl）
fixed_obj = os.path.join(ROOT, "fangnai_v1_fixed.obj")
with open(SRC, encoding="utf-8", errors="replace") as f:
    obj_text = f.readlines()
with open(fixed_obj, "w", encoding="utf-8") as f:
    for line in obj_text:
        if line.startswith("mtllib"):
            f.write("mtllib 朝武芳乃-v1.mtl\n")
        else:
            f.write(line)
import shutil; shutil.copy(os.path.join(ASSET, "朝武芳乃-v1.mtl"), os.path.join(ROOT, "朝武芳乃-v1.mtl"))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.obj_import(filepath=fixed_obj)
mesh = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = mesh; mesh.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
# OBJ importer 对 y-up 已自动转换，手臂此时应沿 Blender 的 X 轴展开
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

co = np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get('co', co)
co = co.reshape(-1,3)
w = np.array(mesh.matrix_world); co = (co @ w[:3,:3].T) + w[:3,3]
# 手臂必须沿 ±X 展开；若沿 Y（OBJ z 轴），整块网格绕 Z 转 90°
span_x = np.ptp(co[:,0]); span_y = np.ptp(co[:,1])
if span_y > span_x:
    mesh.rotation_euler[2] = math.radians(90)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    R = np.array([[0,-1,0],[1,0,0],[0,0,1]], dtype=float)
    co = co @ R.T
    step("rotated_arms_to_x", span_x_before=round(float(span_x),3), span_y_before=round(float(span_y),3))
height = co[:,2].max() - co[:,2].min()
step("import", verts=len(co), height=round(float(height),4),
     xmax=round(float(np.abs(co[:,0]).max()),3), zmax=round(float(np.abs(co[:,2]).max()),3))

# 2. 关节反推（blender 空间：x=臂展, z=身高）。本模型：肩 z≈0.73 手臂水平，腕 x≈0.28，指尖 x≈0.333
arm_x = np.abs(co[:,0]).max()          # 0.333 指尖
arm_band = co[(np.abs(co[:,0])>0.10)&(co[:,2]>0.6)&(co[:,2]<0.8)]
sh_z = float(arm_band[:,2].mean())     # 手臂中轴高度 ≈ 肩高
sh_x = 0.097                            # 肩宽（z0.85+ 带实测 max|x|）
wr_x = 0.28                             # 腕（臂展 0.333 的 ~85%）
el_x = (sh_x + wr_x)/2
wr_z = sh_z
shoulder_c = np.array([sh_x, 0, sh_z+0.01])
wrist_c = np.array([wr_x, 0, wr_z])
hand_c = np.array([arm_x, 0, wr_z])
step("joints",
     shoulder=[round(float(x),3) for x in shoulder_c],
     wrist=[round(float(x),3) for x in wrist_c],
     hand=[round(float(x),3) for x in hand_c], sh_z=round(sh_z,3))

# 3. metarig
bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object; arm.name = "Fangnai_Metarig"
meta_hi = max(b.head_local.z for b in arm.data.bones)
scale = height / meta_hi
arm.scale = (scale,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# 4. 逐骨摆位：肩/肘/腕/手 + 手指链（T-pose，手臂水平沿 ±x）
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
def V(v, s): return Vector((s*v[0], v[1], v[2]))
sh_x = shoulder_c[0]; sh_z = shoulder_c[2]
wr_x = wrist_c[0];    wr_z = wrist_c[2]
el_x = (sh_x + wr_x)/2; el_z = (sh_z + wr_z)/2 - 0.005   # 肘略垂
TARGET = {
    'shoulder.L': ((0.45*sh_x,0,sh_z+0.02),(sh_x,0,sh_z)),
    'upper_arm.L': ((sh_x,0,sh_z),(el_x,0,el_z)),
    'forearm.L':  ((el_x,0,el_z),(wr_x,0,wr_z)),
    'hand.L':     ((wr_x,0,wr_z),(hand_c[0],0,hand_c[2])),
}
for side,s in (('L',1),('R',-1)):
    for key,(h,t) in TARGET.items():
        n = key.replace('.L', '.'+side)
        b = eb.get(n)
        if b:
            b.head = V(h, s); b.tail = V(t, s)
    # 手指链：沿 x 向外排开，略低于腕
    for finger, xoff in [('thumb',-0.008),('f_index',0.0),('f_middle',0.006),('f_ring',0.012),('f_pinky',0.018)]:
        for seg in range(1,4):
            n = f'{finger}.{seg:02d}.{side}'
            b = eb.get(n)
            if b:
                x0 = wr_x + s*(0.012 + seg*0.012) + s*xoff
                z0 = wr_z - 0.005 - (seg-1)*0.004
                b.head = Vector((s*x0, 0.0, z0))
                b.tail = Vector((s*(x0+0.012), 0.0, z0))
bpy.ops.object.mode_set(mode='OBJECT')
arm.location.x = (co[:,0].min()+co[:,0].max())/2
arm.location.z = co[:,2].min()
bpy.context.view_layer.update()
step("metarig_fitted", scale=round(float(scale),4))

# 5. Generate rig + 骨热
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name = "Fangnai_Rig_V1"
bpy.ops.object.mode_set(mode='OBJECT')
step("rigify_generate", bones=len(rig.data.bones), deform=sum(1 for b in rig.data.bones if b.use_deform))

bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO', keep_transform=True)
bpy.context.view_layer.update()
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
step("weight_stats", unweighted=counts.count(0), max=max(counts), over4=sum(1 for c in counts if c>4))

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
