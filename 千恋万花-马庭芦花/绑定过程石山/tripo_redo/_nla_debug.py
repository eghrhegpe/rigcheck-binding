import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\绑定成品\luhua_sym_animated.blend")
rig=[o for o in bpy.data.objects if o.type=="ARMATURE" and "Metarig" not in o.name][0]
print("RIG:",rig.name)
print("NLA tracks:")
for t in rig.animation_data.nla_tracks:
    acts=[s.action.name for s in t.strips if s.action]
    print("  %s mute=%s strips=%s"%(t.name,t.mute,acts))
print("current action:",rig.animation_data.action.name if rig.animation_data.action else None)
