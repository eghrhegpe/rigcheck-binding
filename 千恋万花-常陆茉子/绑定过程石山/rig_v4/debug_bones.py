"""debug_bones.py — 打印 matsuri_stageA.blend 里 metarig 的 matrix_world 与关键骨坐标"""
import bpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND = argv[argv.index("--blend") + 1]
bpy.ops.wm.open_mainfile(filepath=BLEND)

meta = bpy.data.objects["Matsuri_Metarig"]
print(f"[obj] loc={tuple(round(v,4) for v in meta.location)} "
      f"rot={tuple(round(v,4) for v in meta.rotation_euler)} "
      f"scale={tuple(round(v,4) for v in meta.scale)}")
print(f"[world] {[[round(c,4) for c in r] for r in meta.matrix_world]}")
for nm in ("spine", "spine.006", "upper_arm.L", "hand.L", "thigh.L", "eye.L", "face", "root", "origin"):
    b = meta.data.bones.get(nm)
    if b is None:
        print(f"[bone] {nm}: MISSING")
        continue
    h = meta.matrix_world @ b.head
    t = meta.matrix_world @ b.tail
    print(f"[bone] {nm} h=({h.x:+.3f},{h.y:+.3f},{h.z:+.3f}) t=({t.x:+.3f},{t.y:+.3f},{t.z:+.3f})")
body = bpy.data.objects["Matsuri_Body"]
print(f"[body] world z range: ", end="")
zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]
print(f"[{min(zs):.3f},{max(zs):.3f}]")
