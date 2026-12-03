"""anim_luhua.py — 芦花 idle + walk → NLA → luhua_animated.glb（2026-11-28）

茉子 anim_matsuri 模板原样移植（102 号文档：打键前 IK_FK=1.0，否则 Rigify IK 吞 FK 键、
GLB 烘出恒定假轨道）。对象名/骨架名不同（RIG-Luhua_Rig_V1 / 马庭芦花-v4），控制骨名一致。
"""
import bpy, math, os
from mathutils import Euler

ROOT = r"D:/GameDev/assets-3d-model/千恋万花-鞍马小春/.work/tripo_redo"
SRC = os.path.join(ROOT, "koharu_tripo_afraid.blend")
OUT_GLB = os.path.join(ROOT, "koharu_tripo_animated.glb")
OUT_BLEND = os.path.join(ROOT, "koharu_tripo_animated.blend")

bpy.ops.wm.open_mainfile(filepath=SRC)
arm = bpy.data.objects["Matsuri_Rig"]
arm.name = "RIG-Koharu_Tripo_Rig"
arm.data.name = "Koharu_Tripo_Arm"
mesh = bpy.data.objects["Body"]
mesh.name = "Koharu_Tripo_Body"
mesh.data.name = "Koharu_Tripo_Body"
# 清掉 rtt 试验带进来的 FBX 残留（网格+骨架+其动作），别让它混进交付 GLB
for _o in [o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("tripo_node")]:
    bpy.data.objects.remove(_o, do_unlink=True)
_fba=[o for o in bpy.data.objects if o.type=="ARMATURE" and o.name=="Armature"]
for _o in _fba: bpy.data.objects.remove(_o, do_unlink=True)
for _a in [a for a in bpy.data.actions if a.name.startswith("Armature|")]:
    bpy.data.actions.remove(_a)
sc = bpy.context.scene
FPS = 30

MODE = arm.pose.bones["thigh_fk.L"].rotation_mode
print("LH rot_mode:", MODE)

IKFK_BONES = ["thigh_parent.L", "thigh_parent.R",
              "upper_arm_parent.L", "upper_arm_parent.R"]
for bn in IKFK_BONES:
    arm.pose.bones[bn]["IK_FK"] = 1.0
print("LH IK_FK -> 1.0 on", IKFK_BONES)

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
print("LH idle frames:", CYC_I)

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
print("LH walk frames:", CYC_W)

bpy.ops.object.mode_set(mode="OBJECT")

pre = [a for a in bpy.data.actions if "retarget" in a.name]
for a in pre:
    a.use_fake_user = True
import os, glob
REFIT = os.path.join(ROOT, "refit")
for img in list(bpy.data.images):
    if img.packed_file is not None:
        continue
    m = [f for f in glob.glob(os.path.join(REFIT, img.name + "*")) if not f.endswith(".mtl")]
    if img.name.startswith("texture_pbr_20250901") and m:
        img.filepath = m[0]
        try:
            img.reload()
            img.pack()
            print("PACKED", img.name, os.path.basename(m[0]))
        except Exception as e:
            print("PACK_FAIL", img.name, e)
    else:
        print("DROP_UNUSED_IMG", img.name)
for act, cyc in ((act_i, CYC_I), (act_w, CYC_W)):
    track = arm.animation_data.nla_tracks.new()
    track.name = act.name
    strip = track.strips.new(name=act.name, start=1, action=act)
    strip.action_frame_start = 1
    strip.action_frame_end = cyc + 1
for a in pre:
    track = arm.animation_data.nla_tracks.new()
    track.name = a.name
    fr = a.frame_range
    strip = track.strips.new(name=a.name, start=int(fr[0]), action=a)
    strip.action_frame_start = fr[0]
    strip.action_frame_end = fr[1]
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
print("LH_ANIM_DONE", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
