import bpy, sys, json
work = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=work)
arm = bpy.data.objects["RIG-Fangnai_Sym_Rig"]
act = arm.animation_data.action if arm.animation_data else None
out = {"action": act.name if act else None, "owners": []}
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        out["owners"].append([ob.name, ob.animation_data.action.name])

paths = []
if act:
    out["slots"] = [s.identifier for s in getattr(act, "slots", [])]
    for layer in getattr(act, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cb in getattr(strip, "channelbags", []):
                paths.extend(fc.data_path for fc in cb.fcurves)
    out["n_total"] = len(paths)
    out["sample"] = paths[:5]
    out["neck_like"] = [p for p in paths if "neck" in p.lower()][:5]
    out["n_neck"] = sum(1 for p in paths if "neck" in p.lower())

print("JSON_BEGIN"); print(json.dumps(out, ensure_ascii=False)); print("JSON_END")
