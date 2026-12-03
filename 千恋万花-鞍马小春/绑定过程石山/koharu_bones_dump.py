"""把交付件的 DEF 骨链坐标全导出，用于判「骨在不在肢体里」。"""
import bpy, json, os, sys
import numpy as np

ROOT = sys.argv[sys.argv.index("--") + 1:][0]
GLB = os.path.join(ROOT, sys.argv[sys.argv.index("--") + 2:][0])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
mat = arm.matrix_world

rows = []
for b in arm.data.bones:
    if not b.name.startswith("DEF-"):
        continue
    h = mat @ b.head_local
    t = mat @ b.tail_local
    rows.append({
        "bone": b.name,
        "head": [round(float(x), 4) for x in h],
        "tail": [round(float(x), 4) for x in t],
        "len": round(float((t - h).length), 4),
        "deform": bool(b.use_deform),
    })

rows.sort(key=lambda r: -r["head"][2])
print(json.dumps(rows, ensure_ascii=False))
outp = os.path.join(ROOT, ".work", "koharu_def_bones.json")
with open(outp, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
print("WROTE", outp, len(rows))
