"""stageF_export.py — matsuri_tex_baked.blend → 绑定成品 v5（blend + deform-only GLB）

导出参数照 stageC：use_selection + export_def_bones（漏了会把 metarig 导成第二 skin）。
贴图已 pack 进 blend，GLB 里 basecolor 会内嵌。

跑法（cwd = 仓库根）：
  blender -b .work/tex_v1/matsuri_tex_baked.blend --python .work/tex_v1/stageF_export.py -- \
      --blend 绑定成品/matsuri_rigged_v5.blend --glb 绑定成品/matsuri_rigged_v5.glb
"""
import bpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND_OUT = argv[argv.index("--blend") + 1]
GLB_OUT = argv[argv.index("--glb") + 1]

rig = bpy.data.objects["Matsuri_Rig"]
mesh = bpy.data.objects["Matsuri_Body"]

# 自检：贴图必须已打包、UV 层必须存在
img = bpy.data.images.get("matsuri_basecolor")
assert img is not None, "basecolor image missing"
assert img.packed_file is not None, "basecolor not packed"
assert mesh.data.uv_layers, "no UV layer"
print(f"[stageF] image={img.name} size={img.size[0]}x{img.size[1]} packed=OK")

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print("[stageF] saved ->", BLEND_OUT)

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB",
                          use_selection=True, export_def_bones=True,
                          export_apply=False, export_animations=False,
                          export_skins=True, export_yup=True)
print("[stageF] exported ->", GLB_OUT)
