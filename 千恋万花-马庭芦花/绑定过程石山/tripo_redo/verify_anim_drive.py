import bpy
BLEND=r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\.work\tripo_redo\luhua_sym_animated.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
rig=[o for o in bpy.data.objects if o.type=="ARMATURE" and "Luhua_Rig" in o.name][0]
scn=bpy.context.scene
bone=rig.pose.bones.get("DEF-upper_arm.L")
positions=[]
for f in [1,20,40,60,90,120]:
    scn.frame_set(f)
    mw=rig.matrix_world @ bone.matrix
    positions.append((f,mw.translation.copy()))
base=positions[0][1]; md=0
for f,p in positions:
    d=(p-base).length*1000; md=max(md,d)
    print(f"  f={f:3d} 距f1={d:.2f}mm")
print("max disp:",round(md,2),"mm  >1mm=真动画")
