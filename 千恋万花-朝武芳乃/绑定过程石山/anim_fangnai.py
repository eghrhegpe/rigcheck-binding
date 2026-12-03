"""anim_fangnai.py — 芳乃 idle + walk → NLA → fangnai_animated.glb（2026-11-28）

芦花/茉子 anim 模板原样移植（102 号：打键前 IK_FK=1.0，否则 Rigify IK 吞 FK 键、
GLB 烘出恒定假轨道）。诊断确认 14 根控制骨齐全、rot_mode QUATERNION、脸朝 -Y、
网格 fangnai_v1_fixed（贴图版）；只换对象名与输出名。
"""
import bpy, math, os
from mathutils import Euler

ROOT = "D:/GameDev/assets-3d-model/千恋万花-朝武芳乃"
SRC = os.path.join(ROOT, "绑定成品/fangnai_rigged_tex.blend")
OUT_GLB = os.path.join(ROOT, "绑定成品/fangnai_animated.glb")
OUT_BLEND = os.path.join(ROOT, "绑定成品/fangnai_animated.blend")

bpy.ops.wm.open_mainfile(filepath=SRC)
arm = bpy.data.objects["Fangnai_Rig_V1"]
mesh = bpy.data.objects["fangnai_v1_fixed"]
sc = bpy.context.scene
FPS = 30

MODE = arm.pose.bones["thigh_fk.L"].rotation_mode
print("FN rot_mode:", MODE)

IKFK_BONES = ["thigh_parent.L", "thigh_parent.R",
              "upper_arm_parent.L", "upper_arm_parent.R"]
for bn in IKFK_BONES:
    arm.pose.bones[bn]["IK_FK"] = 1.0
print("FN IK_FK -> 1.0 on", IKFK_BONES)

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
print("FN idle frames:", CYC_I)

# ---- walk: 60 帧步态周期 ----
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
print("FN walk frames:", CYC_W)

bpy.ops.object.mode_set(mode="OBJECT")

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
print("FN_ANIM_DONE", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
