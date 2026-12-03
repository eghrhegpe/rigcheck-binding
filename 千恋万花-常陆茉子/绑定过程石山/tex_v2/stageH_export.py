"""stageH_export.py — matsuri_tex_v2.blend → 绑定成品 v6（blend + deform-only GLB）

导出参数照 stageF/stageC：use_selection + export_def_bones（漏了会把 metarig 导成第二 skin）。
跑法（cwd = 仓库根）：
  blender -b 千恋万花-常陆茉子/.work/tex_v2/matsuri_tex_v2.blend \
      --python 千恋万花-常陆茉子/.work/tex_v2/stageH_export.py -- \
      --blend 千恋万花-常陆茉子/绑定成品/matsuri_rigged_v6.blend \
      --glb 千恋万花-常陆茉子/绑定成品/matsuri_rigged_v6.glb
"""
import bpy, sys

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND_OUT = argv[argv.index("--blend") + 1]
GLB_OUT = argv[argv.index("--glb") + 1]

rig = bpy.data.objects["Matsuri_Rig"]
mesh = bpy.data.objects["Matsuri_Body"]

img = bpy.data.images.get("matsuri_basecolor_v3")
assert img is not None, "basecolor_v2 image missing"
assert img.packed_file is not None, "basecolor_v2 not packed"
assert mesh.data.uv_layers, "no UV layer"
print(f"[stageH] image={img.name} size={img.size[0]}x{img.size[1]} packed=OK")

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print("[stageH] saved ->", BLEND_OUT)

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB",
                          use_selection=True, export_def_bones=True,
                          export_apply=False, export_animations=False,
                          export_skins=True, export_yup=True)
print("[stageH] exported ->", GLB_OUT)
