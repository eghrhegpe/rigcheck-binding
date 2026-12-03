"""stageC_reexport.py — 只修导出：matsuri_v4.blend → deform-only GLB（单 skin）

v4 首版 GLB 有 2 个 skin（Matsuri_Rig 160 + Matsuri_Metarig 159 = 319 joints）：
stageB 导出没带 use_selection，metarig 被连带导出。几何/权重没动，
只需重导出 + 重跑 glb_gate / glb_probe 验证数字不变。

跑法（cwd = 资产根）：
  blender -b --factory-startup -P 千恋万花-常陆茉子\\.work\\rig_v4\\stageC_reexport.py -- \
      --blend <v4.blend> --glb <out.glb>
"""
import bpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND = argv[argv.index("--blend") + 1]
GLB_OUT = argv[argv.index("--glb") + 1]

bpy.ops.wm.open_mainfile(filepath=BLEND)
rig = bpy.data.objects["Matsuri_Rig"]
mesh = bpy.data.objects["Matsuri_Body"]

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB",
                          use_selection=True, export_def_bones=True,
                          export_apply=False, export_animations=False,
                          export_skins=True, export_yup=True)
print(f"[stageC] exported {GLB_OUT}")
