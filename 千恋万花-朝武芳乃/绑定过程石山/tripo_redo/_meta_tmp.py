import bpy, sys
argv=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
for o in bpy.data.objects:
    if o.type=="ARMATURE":
        print("ARM:", o.name, "bones:", len(o.data.bones), "hide:", o.hide_viewport)
print("--- bones with leg-ish names ---")
for o in bpy.data.objects:
    if o.type!="ARMATURE": continue
    for b in o.data.bones:
        n=b.name.lower()
        if any(k in n for k in ("thigh","shin","foot","toe","leg","hip","pelvis","knee","ankle")):
            print(f"{b.name:<28} head=({b.head_local.x:+.4f},{b.head_local.y:+.4f},{b.head_local.z:+.4f}) tail=({b.tail_local.x:+.4f},{b.tail_local.y:+.4f},{b.tail_local.z:+.4f}) parent={b.parent.name if b.parent else '-'}")
print("--- mesh objects ---")
for o in bpy.data.objects:
    if o.type=="MESH": print(o.name, len(o.data.vertices), "groups:", len(o.vertex_groups))
