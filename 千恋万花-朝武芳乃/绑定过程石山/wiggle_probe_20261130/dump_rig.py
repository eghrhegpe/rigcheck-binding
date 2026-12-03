import bpy, sys, json

blend = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=blend)

out = {"file": blend, "objects": [], "armatures": {}}
for ob in bpy.data.objects:
    out["objects"].append({"name": ob.name, "type": ob.type,
                           "verts": len(ob.data.vertices) if ob.type == 'MESH' else None,
                           "parent": ob.parent.name if ob.parent else None})
    if ob.type == 'ARMATURE':
        bones = []
        for b in ob.pose.bones:
            bones.append({"name": b.name, "parent": b.parent.name if b.parent else None,
                          "connect": b.bone.use_connect,
                          "deform": b.bone.use_deform})
        out["armatures"][ob.name] = bones

print("JSON_BEGIN")
print(json.dumps(out, ensure_ascii=False))
print("JSON_END")
