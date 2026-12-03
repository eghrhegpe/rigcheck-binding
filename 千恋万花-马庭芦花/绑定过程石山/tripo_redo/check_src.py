import bpy
base=r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\.work\tripo_redo"
bpy.ops.wm.open_mainfile(filepath=base+"\luhua_tripo_animated.blend")
arms=[o.name for o in bpy.data.objects if o.type=='ARMATURE']
acts=[a.name for a in bpy.data.actions]
print("ARM:",arms)
print("ACT:",acts)
