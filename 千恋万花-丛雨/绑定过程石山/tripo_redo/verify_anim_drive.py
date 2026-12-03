import bpy
BLEND=r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\tripo_redo\congyu_sym_animated.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
rig=[o for o in bpy.data.objects if o.type=="ARMATURE" and "Congyu_Rig" in o.name][0]
scn=bpy.context.scene
bone=rig.pose.bones.get("DEF-upper_arm.L")
print("bone:",bone.name if bone else "NONE")
# NLA已驱动, 直接设帧读位移
positions=[]
for f in [1,20,40,60,90,120]:
    scn.frame_set(f)
    mw=rig.matrix_world @ bone.matrix
    positions.append((f,mw.translation.copy()))
base=positions[0][1]
md=0
for f,p in positions:
    d=(p-base).length*1000; md=max(md,d)
    print(f"  f={f:3d} ({p.x:.4f},{p.y:.4f},{p.z:.4f}) 距f1={d:.2f}mm")
print("max disp:",round(md,2),"mm  >1mm=真动画")
