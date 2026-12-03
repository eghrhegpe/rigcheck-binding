"""walk 循环动画（温和包线）→ GLB（2026-11-28）

包线：大腿 X ±30°、膝盖 0..50°、手臂 X ±20°、torso 前倾 5°+侧摆 3°。
一个完整步态周期 = 60 帧 @30fps（左右各一步）。
腿是 FK 链（thigh_fk → shin_fk → foot_fk），欧拉rot_mode 待验证，脚本里自动探测。
"""
import bpy
import math

arm = bpy.data.objects['Fangnai_Rig_V1']
sc = bpy.context.scene
FPS = 30
CYCLE = 60  # 一个步态周期

act = bpy.data.actions.new("walk_cycle")
act.use_fake_user = True
arm.animation_data_create()
arm.animation_data.action = act
print("rot_mode thigh:", arm.pose.bones['thigh_fk.L'].rotation_mode)

# 检查 rot_mode 再决定写欧拉还是四元数
MODE = arm.pose.bones['thigh_fk.L'].rotation_mode
USE_QUAT = MODE.startswith('QUATERNION')

def key_bone(bone, frame, rot_euler=None, loc=None):
    """给控制骨打关键帧——必须走 pb.keyframe_insert（Blender 5.x slotted action，
    手写 act.fcurves.new 写进 legacy 层，求值器/导出器都读不到 → 动画全静止）"""
    pb = arm.pose.bones[bone]
    if rot_euler is not None:
        if USE_QUAT:
            q = (Euler([math.radians(a) for a in rot_euler], 'XYZ')).to_quaternion()
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=frame)
        else:
            pb.rotation_euler = [math.radians(a) for a in rot_euler]
            pb.keyframe_insert('rotation_euler', frame=frame)

from mathutils import Euler

# ---- 步态关键帧（温和包线） ----
# 相位: 0(触地) → 0.25(蹬地) → 0.5(触地另一腿) → 0.75 → 1.0
# thigh: X 前摆+30 后摆-30 交替; shin: 膝盖只在摆动相弯 0..50; 手臂反向摆 ±20; torso 前倾5侧摆3
def phase_frames():
    """生成 (frame, L_thigh_deg, R_thigh_deg, L_knee, R_knee, L_arm, R_arm, torso_lean, torso_side)"""
    frames = []
    for i in range(CYCLE + 1):
        f = i
        t = 2 * math.pi * i / CYCLE
        lt = 30 * math.sin(t)          # L thigh 前后摆
        rt = 30 * math.sin(t + math.pi)
        # 膝盖：只在腿后摆→前摆过渡时弯（简化：sin 2t 半周期，保持 ≥0）
        lk = max(0.0, 50 * math.sin(t + math.pi * 0.5) * 0.5) if math.sin(t + math.pi*0.5) > 0 else 0.0
        rk = max(0.0, 50 * math.sin(t + math.pi * 0.5 + math.pi) * 0.5) if math.sin(t + math.pi*0.5 + math.pi) > 0 else 0.0
        la = -20 * math.sin(t)         # 手臂与同侧腿反向
        ra = 20 * math.sin(t)
        lean = 5                        # 前倾常值
        side = 3 * math.sin(2 * t)     # 侧摆双频
        frames.append((f, lt, rt, lk, rk, la, ra, lean, side))
    return frames

# 直接 key DEF 骨（跳过约束链）——glTF 导出器采样显式 fcurve，
# 控制骨→约束→DEF 的间接驱动在导出时丢失（实测 159 accessor 全静止）。
# DEF 骨在 local 空间的 rest 方向与其几何对齐，X 摆转叠加在 rest quat 上。
def key_def_direct(bone, frame, rx_deg):
    pb = arm.pose.bones[bone]
    rest = pb.bone.matrix_local.to_quaternion()   # rest armature-space
    swing = Euler([math.radians(rx_deg), 0, 0], 'XYZ').to_quaternion()
    # 摆转在骨骼局部空间：basis = rest_inv @ swing @ rest 近似；直接乘在 basis 上
    pb.rotation_quaternion = (swing @ rest).normalized()
    pb.keyframe_insert('rotation_quaternion', frame=frame)

for (f, lt, rt, lk, rk, la, ra, lean, side) in phase_frames():
    key_def_direct('DEF-thigh.L', f, -lt)
    key_def_direct('DEF-thigh.R', f, -rt)
    key_def_direct('DEF-shin.L', f, lk)
    key_def_direct('DEF-shin.R', f, rk)
    key_def_direct('DEF-upper_arm.L', f, la)
    key_def_direct('DEF-upper_arm.R', f, ra)

print("WALK keys:", len(act.fcurves), "curves")
fc0 = act.fcurves[0]
print("FC0:", fc0.data_path, "idx", fc0.array_index)
for kp in fc0.keyframe_points:
    print("  KP f=%.0f v=%.4f" % (kp.co[0], kp.co[1]))
# thigh.L 的 X 分量 (index=1)
for fc in act.fcurves:
    if "thigh_fk.L" in fc.data_path and fc.array_index == 1:
        print("THIGH_L_X keys:")
        for kp in fc.keyframe_points:
            print("  KP f=%.0f v=%.4f" % (kp.co[0], kp.co[1]))
        break

# 关键修复（2026-11-28 动画丢失根因）：控制骨动画必须 bake 到 DEF 骨。
# glTF 导出器只采样显式 fcurve；DEF 骨的 COPY_TRANSFORMS 约束求值结果不进 GLB
# （实测 159 个 rotation accessor 全静止）。Bake 后 DEF 骨带显式曲线，导出即有值。
# 手动 bake v2：走 pb.keyframe_insert（slot 层）——act.fcurves.new 是 legacy 层，
# 导出器和求值器都读不到（2026-11-28 实测根因）
def bake_bone2(bone_name):
    pb = arm.pose.bones[bone_name]
    rest_inv = pb.bone.matrix_local.inverted()
    for f in range(1, CYCLE + 2):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        parent_m = pb.parent.matrix if pb.parent else arm.matrix_world
        local = rest_inv @ (parent_m.inverted() @ pb.matrix)
        pb.matrix_basis = local
        pb.keyframe_insert('rotation_quaternion', frame=f)
        pb.keyframe_insert('location', frame=f)

def bake_all_def():
    for pb in arm.pose.bones:
        if pb.name.startswith('DEF-'):
            bake_bone2(pb.name)
bake_all_def()
print("BAKED, fcurves now:", len(act.fcurves))
print("ACT range:", act.frame_range[:])  # 关键：frame_range 为 0 会导致导出静止

# NLA（glTF 导出器要求）
track = arm.animation_data.nla_tracks.new()
strip = track.strips.new(name="walk_cycle", start=1, action=act)
strip.action_frame_start = 1
strip.action_frame_end = CYCLE + 1

sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = CYCLE + 1

# 导出
ob = bpy.data.objects['fangnai_v1_fixed']
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
arm.animation_data.action = act  # ACTIONS 模式导当前 action
bpy.ops.export_scene.gltf(filepath='fangnai_walk.glb', export_format='GLB', use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False,
    export_animation_mode='ACTIONS')
print("EXPORTED fangnai_walk.glb")
# --- 会话内验证：重新 import 刚导出的 GLB，读 thigh rotation keys ---
bpy.ops.import_scene.gltf(filepath='fangnai_walk.glb')
import json as _json
import struct as _struct
data = open('fangnai_walk.glb','rb').read()
ln = _struct.unpack('<I', data[12:16])[0]
js = _json.loads(data[20:20+ln])
anims = js.get('animations', [])
print("RECHECK anims:", len(anims), "channels:", len(anims[0]['channels']) if anims else 0)
# 找 acc: accessor of thigh rotation——直接看 accessor min/max 是否有变化
if anims:
    samplers = anims[0]['samplers']
    acc_idx = samplers[1]['output']  # 第2个通道的 output
    # 全局找 ROT channels 的 accessor，检查 min/max
    accs = js['accessors']
    import itertools
    rot_accs = set()
    for ch in anims[0]['channels']:
        if ch['sampler'] < len(samplers):
            a = samplers[ch['sampler']]['output']
            if accs[a].get('type') == 'VEC4':
                rot_accs.add(a)
    varying = 0
    for a in rot_accs:
        if 'max' in accs[a] and 'min' in accs[a]:
            mx, mn = accs[a]['max'], accs[a]['min']
            if max(abs(m-x) for m,x in zip(mx,mn)) > 0.01:
                varying += 1
    print("ROT accessors with real variation:", varying, "of", len(rot_accs))
