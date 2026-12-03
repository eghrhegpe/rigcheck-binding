"""渲染两个姿势: 抬左腿+转头 / 抬右臂, 目检裙摆与马尾是否跟随."""
import bpy, math, os, sys
outdir = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\绑定成品\luhua_rigged_v2.blend")
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
scene = bpy.context.scene
for ob in list(bpy.data.objects):
    if ob.name.startswith(("WGT-", "bv_")):
        bpy.data.objects.remove(ob, do_unlink=True)
cam_data = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam_data.type = 'ORTHO'; cam_data.ortho_scale = 1.1
light = bpy.data.objects.new("L", bpy.data.lights.new("L", 'SUN'))
scene.collection.objects.link(light); light.rotation_euler = (math.radians(60), 0, math.radians(30))
scene.render.engine = 'BLENDER_WORKBENCH'

rig.data.pose_position = 'POSE'
# 后台下 rigify UI 脚本被禁用, ORG-* 上 FK/IK 两条 COPY_TRANSFORMS influence 都是 1 (无驱动),
# 永远 IK 赢 → 手动关掉 IK 影响, FK 才生效
for pb in rig.pose.bones:
    for c in pb.constraints:
        if c.type == 'COPY_TRANSFORMS' and c.subtarget and '_ik.' in c.subtarget:
            c.influence = 0.0
import numpy as _np
def evalco():
    dg = bpy.context.evaluated_depsgraph_get()
    me = mesh.evaluated_get(dg).to_mesh()
    c = _np.array([[v.co.x, v.co.y, v.co.z] for v in me.vertices])
    mesh.evaluated_get(dg).to_mesh_clear()
    return c
_co0 = evalco()

def pose_bone(n, mode, val):
    pb = rig.pose.bones.get(n)
    if pb is None:
        print("MISS", n, flush=True); return
    if mode == "rotZ":
        pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, math.radians(val))
    elif mode == "rotX":
        pb.rotation_mode = 'XYZ'; pb.rotation_euler = (math.radians(val), 0, 0)
    elif mode == "loc":
        pb.location = val

def shoot(tag, deg_arm, deg_head, deg_leg):
    bpy.ops.object.mode_set(mode='POSE')
    for pb in rig.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    if deg_arm: pose_bone("hand_ik.L", "loc", (0.05, -0.12, 0.28))
    if deg_head: pose_bone("head", "rotX", deg_head)
    if deg_leg: pose_bone("foot_ik.L", "loc", (0.02, -0.22, 0.22))
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    _co1 = evalco()
    print(f"POSE_DELTA {tag}: max={round(float(_np.linalg.norm(_co1-_co0,axis=1).max())*1000,1)}mm", flush=True)
    cam.location = (0, -1.2, 0.5); cam.rotation_euler = (math.radians(90), 0, 0)
    scene.render.filepath = os.path.join(outdir, f"pose_{tag}.png")
    bpy.ops.render.render(write_still=True)

shoot("rest", 0, 0, 0)
shoot("arm_head", 60, 25, 0)
shoot("leg", 0, 0, 40)
print("POSE_RENDER_DONE")
