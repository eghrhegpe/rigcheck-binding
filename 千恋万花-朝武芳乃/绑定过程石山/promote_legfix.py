"""把腿骨重摆后的 rig 提升进交付件（先备份旧的）。

做三件事：
  1. rig/mesh 改名回交付口径（RIG-Fangnai_Sym_Rig / Fangnai_Sym_Body）；
  2. 存 绑定成品/fangnai_sym_animated.blend；
  3. 导 绑定成品/fangnai_sym_animated.glb（导出参数与旧件一致）。

原件必须先备份到 .work/backup_pre_legfix_20261129/（不覆盖既有备份）。
"""
import bpy
import os
import shutil
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NEW_BLEND = argv[0]
OLD_BLEND = argv[1]
OLD_GLB = argv[2]
OUT_BLEND = argv[3]
OUT_GLB = argv[4]
BACKUP_DIR = argv[5]

os.makedirs(BACKUP_DIR, exist_ok=True)
for p in (OLD_BLEND, OLD_GLB):
    if os.path.exists(p):
        dst = os.path.join(BACKUP_DIR, os.path.basename(p))
        shutil.copy2(p, dst)
        print("[backup]", dst)

bpy.ops.wm.open_mainfile(filepath=NEW_BLEND)
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and "RIG" in o.name][0]
rig.name = "RIG-Fangnai_Sym_Rig"
rig.data.name = "RIG-Fangnai_Sym_Rig"
body = [o for o in bpy.data.objects if o.type == "MESH" and "WGT-" not in o.name
        and not o.name.startswith("VIS-") and len(o.data.vertices) > 1000]
body = max(body, key=lambda o: len(o.data.vertices))
body.name = "Fangnai_Sym_Body"
body.data.name = "Fangnai_Sym_Body"
print("[rename] rig:", rig.name, "mesh:", body.name)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("[save]", OUT_BLEND)

bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + [body]:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False,
)
print("[export]", OUT_GLB, os.path.getsize(OUT_GLB))
