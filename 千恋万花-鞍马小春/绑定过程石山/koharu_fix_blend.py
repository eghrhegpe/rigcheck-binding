"""小春帧错位修复（.blend 侧）：网格顶点对平面 x=y 反射 + 翻法线 → 重导 GLB。

输入：绑定成品/koharu_sym_animated.blend（指针件的源）
输出：.work/koharu_sym_fixed.blend + .work/koharu_sym_fixed.glb（导出参数与
      .work/tripo_redo/move_anim_to_sym.py 完全一致：只导 rig + deform mesh，
      use_selection / export_skins / export_animations / export_def_bones / influence_nb=4 / export_yup）
不做：不改骨架、不改权重、不改贴图、不改动画。
"""
import bpy, os, sys
import numpy as np

ROOT = sys.argv[sys.argv.index("--") + 1:][0]
SRC_BLEND = os.path.join(ROOT, "绑定成品/koharu_sym_animated.blend")
OUT_BLEND = os.path.join(ROOT, ".work/koharu_sym_fixed.blend")
OUT_GLB = os.path.join(ROOT, ".work/koharu_sym_fixed.glb")

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

body = [o for o in bpy.data.objects
        if o.type == "MESH" and len(o.data.vertices) > 100][0]
rig = [o for o in bpy.data.objects
       if o.type == "ARMATURE" and "Sym_Rig" in o.name][0]
print("[fix] body:", body.name, len(body.data.vertices),
      "matrix_world identity:", body.matrix_world == __import__("mathutils").Matrix.Identity(4))
print("[fix] rig:", rig.name, "bones:", len(rig.data.bones))

co = np.empty(len(body.data.vertices) * 3)
body.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
co2 = co.copy()
co2[:, 0] = co[:, 1]
co2[:, 1] = co[:, 0]
body.data.vertices.foreach_set("co", co2.reshape(-1))
body.data.flip_normals()          # 反射翻法线
body.data.update()
bpy.context.view_layer.update()
print("[fix] reflected verts; bbox now:")
co3 = np.empty(len(body.data.vertices) * 3)
body.data.vertices.foreach_get("co", co3)
co3 = co3.reshape(-1, 3)
print("   ", [round(float(x), 4) for x in co3.min(axis=0)],
      [round(float(x), 4) for x in co3.max(axis=0)])

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("[fix] saved", OUT_BLEND)

# 只导 rig + 挂在这个 rig 上的 deform mesh（与原导出同参数）
rig_meshes = [o for o in bpy.data.objects
              if o.type == "MESH"
              and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + rig_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
print("[fix] exporting:", [o.name for o in rig_meshes])
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("[fix] GLB", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
print("FIX_DONE")
