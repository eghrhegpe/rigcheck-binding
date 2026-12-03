"""Wiggle 2 headless probe on 芳乃 delivery blend.

Usage: blender -b --factory-startup --python wiggle_probe.py -- <repo> <src.blend> <work.blend>
Answers three questions:
  Q1 can the addon register + run in Blender 5.2 headless?
  Q2 does the spring sim actually move a bone frame by frame?
  Q3 does its bake operator produce curves with >2-frame span (the 133 trap)?
Plus a side check: are there any hair/skirt bones to wiggle at all?
"""
import bpy, sys, json, os

argv = sys.argv[sys.argv.index("--") + 1:]
repo, src, work = argv[0], argv[1], argv[2]
report = {"repo": repo, "src": src, "steps": {}}


def all_fcurves(act):
    """Blender 4.4+ slotted/layered actions: Action.fcurves is gone."""
    try:
        return list(act.fcurves)
    except AttributeError:
        pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


bpy.ops.wm.open_mainfile(filepath=src)
scene = bpy.context.scene
arm = bpy.data.objects.get("RIG-Fangnai_Sym_Rig")

# ---- Q0: any secondary-motion bones (hair / skirt / tail / sleeve)?
kw = ("hair", "hairtail", "skirt", "tail", "sleeve", "ribbon", "cloth", "bang")
hits = [b.name for b in arm.pose.bones if any(k in b.name.lower() for k in kw)]
report["steps"]["Q0_secondary_bones"] = {"count": len(hits), "names": hits[:10],
                                          "total_bones": len(arm.pose.bones)}

# ---- Q1: register the addon from a plain repo path
sys.path.insert(0, repo)
q1 = {}
try:
    import wiggle_2
    wiggle_2.register()
    q1["registered"] = True
except Exception as e:
    q1["registered"] = False
    q1["error"] = repr(e)
q1["scene_has_wiggle_prop"] = hasattr(scene, "wiggle")
q1["bone_has_wiggle_prop"] = hasattr(arm.pose.bones[0], "wiggle_tail")
q1["blender_version"] = ".".join(str(v) for v in bpy.app.version)
report["steps"]["Q1_register"] = q1

if not q1.get("registered"):
    print("JSON_BEGIN"); print(json.dumps(report, ensure_ascii=False)); print("JSON_END"); sys.exit(0)

# ---- drive the parent so the spring has something to react to
scene.wiggle_enable = True
bpy.context.view_layer.objects.active = arm
arm.select_set(True)

driver = arm.pose.bones["spine_fk.003"]
driver.rotation_mode = 'QUATERNION'
for f, ang in ((1, 0.0), (8, 0.22), (16, -0.22), (24, 0.0)):
    driver.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    from mathutils import Quaternion
    driver.rotation_quaternion = Quaternion((1, 0, 0), ang)
    driver.keyframe_insert("rotation_quaternion", frame=f)

pb = arm.pose.bones["neck"]
pb.wiggle_tail = True
pb.wiggle_head = False
pb.wiggle_stiff = 400.0
pb.wiggle_damp = 1.0
pb.wiggle_mass = 1.0
# the addon caches an enabled-bone list at load time; refresh it or select() picks nothing
report["steps"]["Q2b_build_list"] = {"before": len(scene.wiggle.list)}
wiggle_2.build_list()
report["steps"]["Q2b_build_list"]["after"] = len(scene.wiggle.list)
report["steps"]["Q2b_build_list"]["neck_enable_flag"] = bool(pb.wiggle_enable)

# ---- Q2: step frames, record tail position in world space
scene.frame_start, scene.frame_end = 1, 24
samples = []
for f in range(1, 25):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    tail = (arm.matrix_world @ pb.tail).copy()
    samples.append([round(tail.x, 5), round(tail.y, 5), round(tail.z, 5)])

uniq = len({tuple(s) for s in samples})
span = 0.0
for i in range(3):
    vals = [s[i] for s in samples]
    span = max(span, max(vals) - min(vals))
report["steps"]["Q2_sim"] = {"unique_positions": uniq, "of_frames": len(samples),
                             "max_axis_span_m": round(span, 5),
                             "first": samples[0], "mid": samples[11]}

# ---- Q3: their bake operator, headless (needs POSE mode + active pose bone)
q3 = {}
try:
    scene.wiggle.bake_overwrite = False
    scene.wiggle.bake_nla = False
    before = len(bpy.data.actions)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    arm.data.bones.active = pb.bone
    with bpy.context.temp_override(scene=scene, object=arm, active_object=arm,
                                   active_pose_bone=pb, selected_pose_bones=[pb],
                                   selected_objects=[arm], selected_editable_objects=[arm]):
        r = bpy.ops.wiggle.bake()
    q3["operator_return"] = list(r)
    q3["actions_before"] = before
    q3["actions_after"] = len(bpy.data.actions)
    act = arm.animation_data.action if arm.animation_data else None
    q3["active_action"] = act.name if act else None
    if act:
        fcs = all_fcurves(act)
        curves = [fc for fc in fcs if 'neck' in fc.data_path]
        q3["neck_curve_count"] = len(curves)
        q3["neck_key_max"] = max((len(fc.keyframe_points) for fc in curves), default=0)
        q3["neck_span_frames"] = sorted({round(fc.keyframe_points[-1].co.x - fc.keyframe_points[0].co.x, 1)
                                         for fc in curves})[:5]
        q3["all_curve_count"] = len(fcs)
        q3["all_key_max"] = max((len(fc.keyframe_points) for fc in fcs), default=0)
except Exception as e:
    q3["error"] = repr(e)
report["steps"]["Q3_bake"] = q3

# ---- Q4: fallback — manual bake straight off matrix_basis (does the sim result survive as curves?)
q4 = {}
try:
    if not q3.get("operator_return") or q3.get("error"):
        pb.rotation_mode = 'QUATERNION'
        act = bpy.data.actions.new("wiggle_manual")
        if not arm.animation_data:
            arm.animation_data_create()
        arm.animation_data.action = act
        for f in range(1, 25):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
        curves = [fc for fc in all_fcurves(act) if 'neck' in fc.data_path]
        spans = {}
        for fc in curves:
            vals = [kp.co.y for kp in fc.keyframe_points]
            if vals:
                spans[fc.data_path.split('.')[-1] + "|" + str(fc.array_index)] = round(max(vals) - min(vals), 5)
        q4["mode"] = "manual_bake_fallback"
        q4["curves"] = len(curves)
        q4["keys_per_curve"] = max((len(fc.keyframe_points) for fc in curves), default=0)
        q4["max_value_span"] = max(spans.values()) if spans else 0.0
        q4["span_by_curve"] = dict(list(spans.items())[:6])
except Exception as e:
    q4["error"] = repr(e)
report["steps"]["Q4_manual_bake"] = q4

bpy.ops.wm.save_as_mainfile(filepath=work)
report["work_file"] = work
print("JSON_BEGIN"); print(json.dumps(report, ensure_ascii=False)); print("JSON_END")
