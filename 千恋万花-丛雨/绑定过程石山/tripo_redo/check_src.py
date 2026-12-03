import bpy
base=r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\tripo_redo"
for f in ["congyu_tripo_animated.blend","stageB_sym.blend"]:
    bpy.ops.wm.open_mainfile(filepath=base+"\\"+f)
    arms=[o.name for o in bpy.data.objects if o.type=='ARMATURE']
    acts=[a.name for a in bpy.data.actions]
    print(f, "| ARM:",arms,"| ACT:",acts)
