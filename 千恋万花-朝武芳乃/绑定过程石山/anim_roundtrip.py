"""最短动画往返：控制骨 3 关键帧 → 导出带动作 GLB（2026-11-28）
动作：torso 绕 Z 左右各 30°（2秒 3帧循环），驱动 DEF 链摆动。
关键：控制骨用四元数（rot_mode 非 XYZ 欧拉）。
"""
import bpy, math, sys
from mathutils import Quaternion

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_glb = argv[argv.index("--glb") + 1] if "--glb" in argv else "anim_test.glb"

arm = bpy.data.objects['Fangnai_Rig_V1']
sc = bpy.context.scene

# 动作
act = bpy.data.actions.new("torso_swing")
act.use_fake_user = True
arm.animation_data_create()
arm.animation_data.action = act

pb = arm.pose.bones['torso']
# 骨通道名：pose.bones路径
_curves = {}
def quat_channel(deg, frame):
    ch = "pose.bones[\"torso\"].rotation_quaternion"
    q = Quaternion((0,0,1), math.radians(deg))
    vals = (q.w, q.x, q.y, q.z)  # index 0=w? Blender quat fcurve order: w,x,y,z -> 0..3
    for idx, val in enumerate(vals):
        if (ch, idx) not in _curves:
            _curves[(ch, idx)] = act.fcurves.new(ch, index=idx)
        kp = _curves[(ch, idx)].keyframe_points.insert(frame, val)
        kp.interpolation = 'BEZIER'
        kp.handle_left_type = kp.handle_right_type = 'AUTO'

# 帧 1: 0°, 帧 24: +30°, 帧 48: -30°, 帧 65: 回 0°（~2.2s @30fps）
for f, deg in ((1, 0), (24, 30), (48, -30), (65, 0)):
    quat_channel(deg, f)

# fcurve 插值平滑
for fc in act.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'BEZIER'
        kp.handle_left_type = kp.handle_right_type = 'AUTO'

# glTF 导出器在 export_animations=True 时要求动作在 NLA 或当前状态可拾取；
# Blender 5.2 实测：推上 NLA track 才导出
track = arm.animation_data.nla_tracks.new()
strip = track.strips.new(name="torso_swing", start=1, action=act)
strip.action_frame_start = 1
strip.action_frame_end = 65
sc.render.fps = 30
sc.frame_start = 1
sc.frame_end = 65
print("ACTION frames 1-65, channels:", len(act.fcurves))
for fc in act.fcurves:
    print("  FC", fc.data_path, idx_str := fc.array_index, "pts:", len(fc.keyframe_points))
print("AD action after set:", arm.animation_data.action)
# 骨骼路径是否存在
print("torso path valid:", arm.path_resolve("pose.bones[\"torso\"].rotation_quaternion") is not None)

# 导出（标准口径 + 动画）
ob = bpy.data.objects['fangnai_v1_fixed']
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=out_glb, export_format='GLB', use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("EXPORTED", out_glb)
