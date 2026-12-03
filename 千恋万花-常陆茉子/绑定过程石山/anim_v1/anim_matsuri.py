"""常陆茉子 动作循环：idle + walk → NLA → matsuri_animated.glb（2026-11-28）

与小春/丛雨 anim 脚本的唯一关键差异：**打键前把四条肢体的 IK_FK 设为 1.0（FK 模式）**。
小春/丛雨脚本没设，Rigify 腿/臂默认 IK_FK=0.0（IK 生效），FK 控制骨被 IK 目标钉住 →
播放时 DEF 骨不动 → glTF 导出器烘出的动画轨道是恒定值（probe_var 实测 span 1~2°）。
本件 probe_fk3 实测：IK_FK=1.0 时 thigh_fk +30° → 网格最大位移 276mm（真变形）。

包线沿用芳乃/小春温和款：walk 大腿 X±30°、膝 0..50°、臂 X±20°、torso 前倾5°侧摆3°，60帧@30fps；
idle 呼吸 chest X±1.6°、hips ±0.8°、头微动、臂微摆，120帧@30fps。
动作必须推 NLA track 才被 glTF 导出器带走（芳乃 anim_roundtrip 结论）。
"""
import bpy, math, os
from mathutils import Euler

ROOT = "D:/GameDev/assets-3d-model/千恋万花-常陆茉子"
SRC = os.path.join(ROOT, "绑定成品/matsuri_rigged_v7.blend")  # v7 = v6 骨架 + 脸/眼/嘴/结部件级精修贴图 v3（.work/tex_v2/stageI）
OUT_GLB = os.path.join(ROOT, "绑定成品/matsuri_animated.glb")
OUT_BLEND = os.path.join(ROOT, "绑定成品/matsuri_animated.blend")

bpy.ops.wm.open_mainfile(filepath=SRC)
arm = bpy.data.objects["Matsuri_Rig"]
mesh = bpy.data.objects["Matsuri_Body"]
sc = bpy.context.scene
FPS = 30

MODE = arm.pose.bones["thigh_fk.L"].rotation_mode
print("MS rot_mode:", MODE)

# ---- 关键修复：切 FK 模式，否则 FK 键被 IK 吞掉 ----
IKFK_BONES = ["thigh_parent.L", "thigh_parent.R",
              "upper_arm_parent.L", "upper_arm_parent.R"]
for bn in IKFK_BONES:
    arm.pose.bones[bn]["IK_FK"] = 1.0   # 不打键：常量属性，每帧评估都是 1.0
print("MS IK_FK -> 1.0 on", IKFK_BONES)

bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")

def key(pb_name, frame, rot_euler):
    pb = arm.pose.bones[pb_name]
    if MODE.startswith("QUATERNION"):
        pb.rotation_quaternion = Euler([math.radians(a) for a in rot_euler], "XYZ").to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    else:
        pb.rotation_euler = [math.radians(a) for a in rot_euler]
        pb.keyframe_insert("rotation_euler", frame=frame)

def reset_keys():
    for pb in arm.pose.bones:
        if MODE.startswith("QUATERNION"):
            pb.rotation_quaternion = (1, 0, 0, 0)
        else:
            pb.rotation_euler = (0, 0, 0)

# ---- idle: 120 帧呼吸循环 ----
CYC_I = 120
act_i = bpy.data.actions.new("idle"); act_i.use_fake_user = True
arm.animation_data_create(); arm.animation_data.action = act_i
reset_keys()
for f in range(0, CYC_I + 1, 4):
    t = 2 * math.pi * f / CYC_I
    key("chest", f, (1.6 * math.sin(t) + 0.4, 0, 0))
    key("hips", f, (0.8 * math.sin(t), 0, 0))
    key("head", f, (1.2 * math.sin(t + 1.0), 0.8 * math.sin(t * 0.5), 0))
    key("upper_arm_fk.L", f, (0, 0, 1.5 * math.sin(t) + 2.0))
    key("upper_arm_fk.R", f, (0, 0, -1.5 * math.sin(t) - 2.0))
print("MS idle frames:", CYC_I)

# ---- walk: 60 帧步态周期（芳乃包线）----
CYC_W = 60
reset_keys()
act_w = bpy.data.actions.new("walk_cycle"); act_w.use_fake_user = True
arm.animation_data.action = act_w
for i in range(CYC_W + 1):
    t = 2 * math.pi * i / CYC_W
    lt, rt = 30 * math.sin(t), 30 * math.sin(t + math.pi)
    lk = max(0.0, 50 * math.sin(t + math.pi * 0.5) * 0.5) if math.sin(t + math.pi * 0.5) > 0 else 0.0
    rk = max(0.0, 50 * math.sin(t + math.pi * 1.5) * 0.5) if math.sin(t + math.pi * 1.5) > 0 else 0.0
    la, ra = -20 * math.sin(t), 20 * math.sin(t)
    key("thigh_fk.L", i, (-lt, 0, 0))
    key("thigh_fk.R", i, (-rt, 0, 0))
    key("shin_fk.L", i, (lk, 0, 0))
    key("shin_fk.R", i, (rk, 0, 0))
    key("upper_arm_fk.L", i, (la, 0, 0))
    key("upper_arm_fk.R", i, (ra, 0, 0))
    key("torso", i, (3 * math.sin(2 * t), 5, 0))
print("MS walk frames:", CYC_W)

bpy.ops.object.mode_set(mode="OBJECT")

# ---- NLA: 每个 action 一条 track（glTF 导出器要求），当前 action 清空 ----
for act, cyc in ((act_i, CYC_I), (act_w, CYC_W)):
    track = arm.animation_data.nla_tracks.new()
    track.name = act.name
    strip = track.strips.new(name=act.name, start=1, action=act)
    strip.action_frame_start = 1
    strip.action_frame_end = cyc + 1
arm.animation_data.action = None
reset_keys()
bpy.context.view_layer.update()

sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = CYC_W + 1

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("MS_ANIM_DONE", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
