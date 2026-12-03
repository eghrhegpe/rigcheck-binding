"""文档读数 vs 视觉：摆出探针同款姿态各渲一张（2026-11-28）
姿态取 glb_probe 的 worst：DEF-spine Z+45（273mm）、DEF-thigh.L X+45（412mm 接缝）、
躯干 twist 组合（1094mm）+ 一个正常 idle 参照。
"""
import bpy, math, sys
from mathutils import Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = argv[argv.index("--out") + 1] if "--out" in argv else "."

arm = bpy.data.objects['Fangnai_Rig_V1']
sc = bpy.context.scene

def setup_render():
    sc.render.engine = 'BLENDER_EEVEE'
    if not sc.world:
        sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = (0.9,0.9,0.9,1)
    key = bpy.data.lights.new('key','SUN'); key.energy = 3
    ko = bpy.data.objects.new('key', key); ko.rotation_euler = (math.radians(50), 0, math.radians(30))
    sc.collection.objects.link(ko)
    cam = bpy.data.cameras.new('cam'); cam.lens = 60
    co = bpy.data.objects.new('cam', cam)
    co.location = (0.9, -1.8, 0.55); co.rotation_euler = (math.radians(85), 0, math.radians(15))
    sc.collection.objects.link(co); sc.camera = co
    sc.render.resolution_x = 640; sc.render.resolution_y = 800

def clear_pose():
    for pb in arm.pose.bones:
        pb.rotation_euler = (0,0,0)
        # Rigify DEF-* 带 COPY_TRANSFORMS（跟回 MCH 控制骨），转 DEF 会被当场拉回。
        # 视觉验证同 GLB 口径：临时禁用约束，让 DEF 骨的自身旋转生效
        for c in pb.constraints:
            if c.type == 'COPY_TRANSFORMS':
                c.mute = True
    bpy.context.view_layer.update()

def rotate(bone, axis, deg):
    pb = arm.pose.bones.get(bone)
    if pb is None:
        print('NO BONE', bone); return
    e = [0.0,0.0,0.0]
    e['XYZ'.index(axis)] = math.radians(deg)
    pb.rotation_euler = Euler(e, 'XYZ')
    bpy.context.view_layer.update()

def shot(name):
    sc.render.filepath = f"{outdir}/pose_{name}.png"
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)

setup_render()
poses = [
    ('idle',      []),
    ('spineZ45',  [('DEF-spine','Z',45)]),
    ('thighL45',  [('DEF-thigh.L','X',45)]),
    ('twist',     [('DEF-spine','Z',45),('DEF-spine.001','Z',45),('DEF-spine.002','Z',45)]),
]
for name, ops in poses:
    clear_pose()
    for b,a,d in ops:
        rotate(b,a,d)
    shot(name)
print('ALL_DONE')
