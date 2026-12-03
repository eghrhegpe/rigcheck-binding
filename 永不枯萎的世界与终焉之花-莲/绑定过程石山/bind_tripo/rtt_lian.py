"""莲: Tripo 42 骨 GLB 库存动画(agree/afraid/angry_01) → 自家 Rigify DEF 骨重定向
   方法 = docs/115 rtt_tripo 本地增量转移(纯旋转), 源从 GLB 导入"""
import bpy, sys, mathutils
ARGS = sys.argv[sys.argv.index("--") + 1:]
SRCGLB, OUT = ARGS[0], ARGS[1]

MAP = {  # UE/Tripo → Rigify DEF（5.2 human metarig：spine.004/005=颈/头）
    "Waist": "DEF-spine", "Spine01": "DEF-spine.001", "Spine02": "DEF-spine.002",
    "Pelvis": "DEF-spine.003", "NeckTwist01": "DEF-spine.004", "Head": "DEF-spine.005",
    "L_Clavicle": "DEF-shoulder.L", "L_Upperarm": "DEF-upper_arm.L",
    "L_Forearm": "DEF-forearm.L", "L_Hand": "DEF-hand.L",
    "L_Thigh": "DEF-thigh.L", "L_Calf": "DEF-shin.L", "L_Foot": "DEF-foot.L",
    "L_ToeBase": "DEF-toe.L",
    "R_Clavicle": "DEF-shoulder.R", "R_Upperarm": "DEF-upper_arm.R",
    "R_Forearm": "DEF-forearm.R", "R_Hand": "DEF-hand.R",
    "R_Thigh": "DEF-thigh.R", "R_Calf": "DEF-shin.R", "R_Foot": "DEF-foot.R",
    "R_ToeBase": "DEF-toe.R",
}
bpy.ops.wm.open_mainfile(filepath=ARGS[2]) if len(ARGS) > 2 else None
# 莲 blend 里唯一骨架 = Lian_Rig (metarig 已删)
tgt = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("TGT", tgt.name, len(tgt.data.bones), "bones")

before = set(bpy.data.actions)
bpy.ops.import_scene.gltf(filepath=SRCGLB)
src = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name not in {tgt.name})
new_acts = [a for a in bpy.data.actions if a not in before]
print("SRC", src.name, len(src.data.bones), "bones  ACTS", [a.name for a in new_acts])
ad = src.animation_data

for src_act in new_acts:
    act_name = ("afraid_retarget" if "afraid" in src_act.name.lower()
                else "agree_retarget" if "agree" in src_act.name.lower()
                else "angry_01_retarget")
    ad.action = src_act
    f0, f1 = (int(round(x)) for x in src_act.frame_range)
    new_act = bpy.data.actions.new(act_name)
    new_act.use_fake_user = True   # 多动作序列: 不打 fake_user 会被当孤儿清掉
    tgt.animation_data.action = new_act
    for t in list(tgt.animation_data.nla_tracks): t.mute = True
    for pb in tgt.pose.bones: pb.rotation_mode = "QUATERNION"
    pairs = []
    for sn, tn in MAP.items():
        spb, tpb = src.pose.bones.get(sn), tgt.pose.bones.get(tn)
        if spb and tpb: pairs.append((spb, tpb))
    print(act_name, "pairs", len(pairs), "frames", f0, f1)
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        for spb, tpb in pairs:
            rs = spb.bone.matrix_local.to_3x3().to_quaternion()
            ls = mathutils.Matrix.LocRotScale(spb.location, spb.rotation_quaternion, spb.scale).to_3x3().to_quaternion()
            d = ls @ rs.inverted()
            rt = tpb.bone.matrix_local.to_3x3().to_quaternion()
            tpb.rotation_quaternion = d @ rt
            tpb.keyframe_insert("rotation_quaternion", frame=f)
    for t in list(tgt.animation_data.nla_tracks): t.mute = False

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
