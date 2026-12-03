"""朝武芳乃 v1 绑骨 v1c：默认 T-pose metarig + 两段式权重（在 dbg_armfit2 成功路径上续）
模型本就是 T-pose，手臂 y≈0.013 与 metarig 手臂 y≈0.014 天然对齐，无需摆位。"""
import bpy, json, os, math
import numpy as np

ROOT = "D:/GameDev/sandbox/20261128-fangnai-rig"
ASSET = "D:/GameDev/assets-3d-model/朝武芳乃"
OUT_BLEND = os.path.join(ROOT, "fangnai_rigged_v1c.blend")
OUT_GLB = os.path.join(ROOT, "fangnai_rigged_v1c.glb")
REPORT = os.path.join(ROOT, "rigging_report_v1c.json")

log = {"variant": "default T-pose metarig + two-stage heat", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw)
    log["steps"].append(rec)
    print(f"[FN] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

# 1. 导入（与 dbg_armfit2 完全一致）
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=os.path.join(ROOT, "fangnai_v1_fixed.obj"))
mesh = bpy.context.object
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
mesh.rotation_euler[2] = math.radians(90)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
# 2. metarig 只缩放不摆位
bpy.ops.preferences.addon_enable(module='rigify')
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object
meta_hi = max(b.head_local.z for b in arm.data.bones)
arm.scale = (0.5059,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# 3. stage1: AUTO 烘热
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO', keep_transform=True)
z1 = sum(1 for v in mesh.data.vertices if not any(g.weight>0.001 for g in v.groups))
step("stage1_meta_heat", zero=z1)

# 4. generate + 改名
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name = "Fangnai_Rig_V1"
bpy.ops.object.mode_set(mode='OBJECT')
bone_map = {}
for b in rig.data.bones:
    if b.use_deform and b.name.startswith("DEF-"):
        bone_map.setdefault(b.name[4:], b.name)
ren = 0
for vg in list(mesh.vertex_groups.keys()):
    if vg in bone_map:
        mesh.vertex_groups[vg].name = bone_map[vg]; ren += 1
mesh.parent = rig
for m in mesh.modifiers:
    if m.type == 'ARMATURE': m.object = rig
bpy.context.view_layer.update()
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
step("stage2_def", renamed=ren, unweighted=counts.count(0), max=max(counts),
     over4=sum(1 for c in counts if c>4))

# 5. 保存导出
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
step("export", glb_bytes=os.path.getsize(OUT_GLB))
with open(REPORT,"w",encoding="utf-8") as f: json.dump(log,f,ensure_ascii=False,indent=2)
print("FN_DONE", flush=True)
