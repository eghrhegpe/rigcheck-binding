"""在 2 段发尾骨链上开抖骨、烘焙进原动作、导出 GLB。

用法：blender -b --factory-startup --python wiggle_hair_bake.py -- <repo> <in.blend> <out.blend> <out.glb> [--clip NAME]
前提：in.blend 已由 fix_fangnai_hair_chain.py --seg 2 生成（含 DEF_hair<island>_01/02）。
"""
import bpy, sys, json, os

a = sys.argv[sys.argv.index("--") + 1:]
repo, IN, OUT_BLEND, OUT_GLB = a[0], a[1], a[2], a[3]
CLIP = a[a.index("--clip") + 1] if "--clip" in a else None

rep = {"in": IN, "clip": CLIP}
bpy.ops.wm.open_mainfile(filepath=IN)

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE" and any(b.name.startswith("DEF-") for b in o.data.bones))
mesh = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))

hair = [b.name for b in arm.pose.bones if b.name.startswith("DEF_hair")]
rep["hair_bones"] = hair

acts = [(ac.name, tuple(round(x, 1) for x in ac.frame_range)) for ac in bpy.data.actions]
rep["actions"] = acts

# ---- pick the clip
if not arm.animation_data:
    arm.animation_data_create()
if CLIP:
    act = bpy.data.actions[CLIP]
elif acts:
    act = bpy.data.actions[acts[0][0]]
else:
    act = None
rep["using_action"] = act.name if act else None
if act:
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
    arm.animation_data.action = act
    slot = getattr(act, "slots", None)
    if slot:
        try:
            arm.animation_data.action_slot = act.slots[0]
        except Exception as e:
            rep["slot_error"] = repr(e)

sc = bpy.context.scene
if act:
    sc.frame_start, sc.frame_end = int(act.frame_range[0]), int(act.frame_range[1])
rep["frame_range"] = [sc.frame_start, sc.frame_end]

# ---- wiggle
sys.path.insert(0, repo)
import wiggle_2
wiggle_2.register()
sc.wiggle_enable = True
bpy.context.view_layer.objects.active = arm
arm.select_set(True)

for i, bn in enumerate(hair):
    pb = arm.pose.bones[bn]
    pb.wiggle_tail = True
    pb.wiggle_head = bool(i)          # 第 2 段连头也跟，链更自然
    pb.wiggle_stiff = 300.0 - 100.0 * i
    pb.wiggle_damp = 1.0
    pb.wiggle_mass = 1.0
wiggle_2.build_list()
rep["enabled_count"] = len(sc.wiggle.list)

# ---- solve, record how much the hair bone actually moves
samples = {}
for bn in hair:
    samples[bn] = []
frames = list(range(sc.frame_start, sc.frame_end + 1))
for f in frames:
    sc.frame_set(f)
    bpy.context.view_layer.update()
    for bn in hair:
        pb = arm.pose.bones[bn]
        t = arm.matrix_world @ pb.tail
        samples[bn].append((round(t.x, 4), round(t.y, 4), round(t.z, 4)))

rep["sim"] = {}
for bn, ss in samples.items():
    uniq = len(set(ss))
    span = max(max(s[i] for s in ss) - min(s[i] for s in ss) for i in range(3))
    rep["sim"][bn] = {"unique": uniq, "of": len(ss), "max_axis_span_m": round(span, 4)}

# ---- bake hair bones into the SAME action (additive: body motion stays)
bpy.ops.object.mode_set(mode="POSE")
for bn in hair:
    pb = arm.pose.bones[bn]
    pb.rotation_mode = "QUATERNION"
for f in frames:
    sc.frame_set(f)
    bpy.context.view_layer.update()
    for bn in hair:
        pb = arm.pose.bones[bn]
        pb.keyframe_insert("rotation_quaternion", frame=f)
        pb.keyframe_insert("location", frame=f)


def all_fcurves(act):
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


baked = {}
if act:
    for fc in all_fcurves(act):
        for bn in hair:
            if fc.data_path.startswith(f'pose.bones["{bn}"]'):
                vals = [kp.co.y for kp in fc.keyframe_points]
                baked[fc.data_path.split(".")[-1] + "|" + str(fc.array_index)] = round(max(vals) - min(vals), 4)
rep["baked_channels"] = len(baked)
rep["baked_max_span"] = max(baked.values()) if baked else 0.0
rep["baked_sample"] = dict(list(baked.items())[:6])

arm.wiggle_freeze = True
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

bpy.ops.object.select_all(action="DESELECT")
for o in (arm, mesh):
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
                          export_skins=True, export_animations=True, export_def_bones=True,
                          export_influence_nb=4, export_yup=True, export_apply=False)
rep["glb"] = OUT_GLB
print("JSON_BEGIN"); print(json.dumps(rep, ensure_ascii=False)); print("JSON_END")
