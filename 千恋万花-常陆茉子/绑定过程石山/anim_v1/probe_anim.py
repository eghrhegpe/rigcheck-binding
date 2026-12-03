"""probe_anim.py — 两件事一次查清：
1) Matsuri_Rig 的 Rigify 控制骨名（idle/walk 要打键的骨）
2) 小春 koharu_animated.glb 重导入后动画是否非 identity（验 5.2 导出 bug 是否真绕过了）
"""
import bpy
import numpy as np

print("=== [1] Matsuri_Rig control bones ===")
bpy.ops.wm.open_mainfile(filepath="D:/GameDev/assets-3d-model/千恋万花-常陆茉子/绑定成品/matsuri_rigged_v5.blend")
rig = bpy.data.objects["Matsuri_Rig"]
want = ("chest", "hips", "head", "torso", "neck", "spine",
        "upper_arm_fk", "forearm_fk", "hand", "thigh_fk", "shin_fk", "foot_fk")
names = [b.name for b in rig.pose.bones]
for w in want:
    hits = [n for n in names if w in n.lower() and not n.startswith("DEF-") and "IK" not in n and "_rk" not in n and "pole" not in n and "org" not in n.lower()]
    print(f"  {w:14s} -> {hits[:6]}")

print("=== [2] reload koharu_animated.glb, check animation non-identity ===")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="D:/GameDev/assets-3d-model/千恋万花-鞍马小春/绑定成品/koharu_animated.glb")
acts = list(bpy.data.actions)
print("  actions:", [(a.name, len(a.groups), sum(len(s.data) for s in (a.layers[0].strips if False else [])) if False else 0) for a in acts])
for a in acts:
    # Blender 5.2: action 用 slots/layers，fcurves 通过 slot
    n_fcurve = 0
    try:
        for slot in a.slots:
            for ln in a.layers[0].strips:
                pass
    except Exception as e:
        pass
    # 通用：遍历所有 channel
    try:
        chans = list(a.channels)
    except Exception:
        chans = []
    print(f"  action '{a.name}': channels={len(chans)}")
    # 采样一条 thigh/upper_arm 旋转轨道，看是否非 identity
    for ch in chans:
        if ("thigh" in ch.array_path.lower() or "arm" in ch.array_path.lower()) and ch.data_path.endswith("rotation_quaternion"):
            vals = []
            for kp in ch.keyframe_points:
                vals.append(tuple(round(v, 3) for v in kp.co))
            print(f"    {ch.array_path}.{ch.data_path}: {len(ch.keyframe_points)} keys, first={vals[:2]}")
            break
