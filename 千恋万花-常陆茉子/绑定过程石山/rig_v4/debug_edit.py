"""debug_edit.py — 进 edit 模式读存储值 + use_connect 标志"""
import bpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=argv[argv.index("--blend") + 1])
meta = bpy.data.objects["Matsuri_Metarig"]
bpy.context.view_layer.objects.active = meta
bpy.ops.object.mode_set(mode="EDIT")
eb = meta.data.edit_bones
for nm in ("spine", "spine.001", "spine.004", "spine.006", "thigh.L", "shin.L",
           "upper_arm.L", "hand.L", "f_index.01.L", "eye.L"):
    b = eb.get(nm)
    if b is None:
        print(f"[E] {nm} MISSING")
        continue
    print(f"[E] {nm} connect={b.use_connect} parent={b.parent.name if b.parent else None} "
          f"h=({b.head.x:+.3f},{b.head.y:+.3f},{b.head.z:+.3f}) "
          f"t=({b.tail.x:+.3f},{b.tail.y:+.3f},{b.tail.z:+.3f})")
