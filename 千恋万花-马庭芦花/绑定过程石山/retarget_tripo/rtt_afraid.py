"""rtt_afraid.py — Tripo FBX 库存动画 → 自家 189 骨 Rigify 重定向试验（docs/113 路径实跑）

用法：
  blender -b 千恋万花-马庭芦花/绑定成品/luhua_animated.blend \
      --python .work/retarget_tripo/rtt_afraid.py -- <fbx路径> <输出blend>

方法：本地增量转移（同 T-pose rest 前提）
  D(f) = L_src(f) @ R_src⁻¹     （源骨 parent 相对空间的旋转增量）
  L_tgt(f) = D(f) @ R_tgt       （写到目标骨同名空间）
仅转 rotation（四元数），location 不动；映射外的骨（twist/手指/发/裙）不动。
"""
import sys
import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
FBX, OUT = ARGS[0], ARGS[1]

MAP = {  # UE/Tripo → Rigify DEF（芦花 5.2 human metarig：spine.004/005=颈/头）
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


def main():
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    before = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=FBX)
    src = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o not in {arm})
    src_act = next(a for a in bpy.data.actions if a not in before)
    print("SRC", src.name, len(src.data.bones), "bones  ACT", src_act.name, src_act.frame_range[:])

    # 源侧逐帧 driven local（matrix_basis），bind 时先到帧
    ad = src.animation_data
    ad.action = src_act
    f0, f1 = (int(round(x)) for x in src_act.frame_range)

    tgt = arm
    new_act = bpy.data.actions.new("afraid_retarget")
    # 5.2 分 slot：先把 current action 换掉避免旧曲线干扰，姿态清零
    # 先把新动作挂到骨架上再 keyframe_insert（否则关键帧写不进任何 action）
    tgt.animation_data.action = new_act
    for t in list(tgt.animation_data.nla_tracks):
        t.mute = True
    for pb in tgt.pose.bones:
        pb.rotation_mode = "QUATERNION"

    pairs = []
    for sn, tn in MAP.items():
        spb, tpb = src.pose.bones.get(sn), tgt.pose.bones.get(tn)
        if spb and tpb:
            pairs.append((spb, tpb))
        else:
            print("MISS", sn, "->", tn, bool(spb), bool(tpb))

    import mathutils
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

    for t in list(tgt.animation_data.nla_tracks):
        t.mute = False

    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("SAVED", OUT, "frames", f0, f1, "pairs", len(pairs))


main()
