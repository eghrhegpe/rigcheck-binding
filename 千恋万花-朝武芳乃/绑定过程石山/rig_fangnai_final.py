"""朝武芳乃 v1 绑定最终版: default T-pose metarig + AUTO heat + generate + DEF rename + export"""
import bpy, json, os, math
from mathutils import Vector

ROOT = "D:/GameDev/sandbox/20261128-fangnai-rig"
OUT_BLEND = os.path.join(ROOT, "fangnai_rigged_final.blend")
OUT_GLB = os.path.join(ROOT, "fangnai_rigged_final.glb")
REPORT = os.path.join(ROOT, "rigging_report_final.json")

log = {"variant": "default T-pose metarig + AUTO heat + generate", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw)
    log["steps"].append(rec)
    print(f"[FN] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath="D:/GameDev/sandbox/20261128-fangnai-rig/fangnai_v1_fixed.obj")
mesh = bpy.context.object
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
mesh.rotation_euler[2]=math.radians(90)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.preferences.addon_enable(module='rigify')
bpy.ops.object.armature_human_metarig_add()
arm=bpy.context.object
arm.scale=(0.502,)*3  # heat 数值稳定性: metarig 指尖不能越过 mesh 指尖
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO', keep_transform=True)
zero=sum(1 for v in mesh.data.vertices if not any(g.weight>0.001 for g in v.groups))
step("stage1_meta_heat", zero=zero)

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name="Fangnai_Rig_V1"
bpy.ops.object.mode_set(mode='OBJECT')
bone_map={}
for b in rig.data.bones:
    if b.use_deform and b.name.startswith("DEF-"):
        bone_map.setdefault(b.name[4:], b.name)
for vg in list(mesh.vertex_groups.keys()):
    if vg in bone_map:
        mesh.vertex_groups[vg].name = bone_map[vg]
mesh.parent=rig
for m in mesh.modifiers:
    if m.type=='ARMATURE': m.object=rig
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
step("stage2_def", zero=counts.count(0), over4=sum(1 for c in counts if c>4), max=max(counts),
     deform_bones=len(rig.data.bones))

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
step("export", glb_bytes=os.path.getsize(OUT_GLB))
with open(REPORT,"w",encoding="utf-8") as f: json.dump(log,f,ensure_ascii=False,indent=2)
print("FN_DONE", flush=True)
