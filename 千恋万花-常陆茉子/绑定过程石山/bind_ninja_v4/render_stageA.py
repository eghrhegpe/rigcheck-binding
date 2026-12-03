# 渲染 stageA：忍者网格（素模）+ Matsuri_Rig 骨架（线框）三视角
# 用法：blender -b --factory-startup --python 本脚本 -- <stageA.blend> <outdir>
import sys, os
from pathlib import Path
import bpy
from math import radians, pi

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <stageA.blend> <outdir>')
    sys.exit(2)
blend_path, outdir = args

bpy.ops.wm.open_mainfile(filepath=blend_path)

# 关掉 WGT 视口件，只留忍者网格 + 骨架
for o in bpy.data.objects:
    if o.name.startswith('WGT-'):
        o.hide_render = True
        if o.name in bpy.context.view_layer.objects:
            o.hide_set(True)

ninja = bpy.data.objects['Ninja_v4_Body']
arm = bpy.data.objects['Matsuri_Rig']
ninja.hide_render = False
arm.hide_render = False

# 相机渲染（后台无视口，shading 设置省略）；骨架 WIRE + 网格 TEXTURED 在相机渲染下
# 叠加效果有限，先渲网格 SOLID + 骨架 WIRE 两张对照
scene = bpy.context.scene
# Workbench + STUDIO 灯（与 mesh_render.py 同口径，后台模式自带打光）
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'SINGLE'
sh.single_color = (0.80, 0.80, 0.82)
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.curvature_ridge_factor = 1.2
sh.curvature_valley_factor = 1.2
sh.background_type = 'VIEWPORT'
sh.background_color = (0.13, 0.13, 0.15)
arm.display_type = 'WIRE'
arm.hide_viewport = False
ninja.display_type = 'SOLID'
ninja.hide_viewport = False

# DEF 骨 → 线段网格（Workbench 下 armature 线框不进相机渲染，用线段网格叠加）
seg_data = []
seg_verts = []
for b in arm.data.bones:
    if not b.name.startswith('DEF-'):
        continue
    i0 = len(seg_verts)
    seg_verts.append((b.head_local[0], b.head_local[1], b.head_local[2]))
    seg_verts.append((b.tail_local[0], b.tail_local[1], b.tail_local[2]))
    seg_data.append((i0, i0 + 1))
skel_me = bpy.data.meshes.new('DEF_overlay')
skel_me.from_pydata(seg_verts, seg_data, [])
skel = bpy.data.objects.new('DEF_overlay', skel_me)
skel.matrix_world = arm.matrix_world
scene.collection.objects.link(skel)
skel.display_type = 'WIRE'

# 相机：覆盖全件 + 余量
import mathutils
zmax = max(v.co.z for v in ninja.data.vertices)
zmin = min(v.co.z for v in ninja.data.vertices)
h = zmax - zmin
cam = bpy.data.objects.get('Camera')
if cam is None:
    camd = bpy.data.cameras.new('Camera')
    cam = bpy.data.objects.new('Camera', camd)
    scene.collection.objects.link(cam)
scene.camera = cam
camd.lens = 80
cam.location = (0, -(h * 1.35), (zmin + zmax) / 2 + 0.05)
cam.rotation_euler = (radians(90), 0, 0)

try:
    os.makedirs(os.path.abspath(outdir))
except FileExistsError:
    pass
# 视角（与 mesh_render 同约定：front 看 -X 侧……不，mesh_render front=(-1,0,0) 是相机朝 +X 看）
# 这里直接用相机四向：front= -Y（忍者面朝 +X？按 rigfit 朝向读数面朝 ±X）——
# 三向都渲，命名按轴向，看图判读
views = {
    'side_y':  ((0, -1.5, (zmin+zmax)/2), (0,0,0)),     # 沿 Y 看（侧面，看左右腿）
    'side_x':  ((-1.5, 0, (zmin+zmax)/2), (0,0,0)),     # 沿 X 看（正面/背面，看前后）
    'top':     ((0, -0.001, 1.6), (90,0,0)),             # 俯视（看站姿排布）
}
for name, (loc, rot) in views.items():
    cam.location = loc
    cam.rotation_euler = [radians(a) for a in rot] if len(rot) == 3 else rot
    scene.render.resolution_x = 700
    scene.render.resolution_y = 1000
    if name == 'top':
        scene.render.resolution_x = 1000
        scene.render.resolution_y = 1000
        cam.rotation_euler = (0, 0, 0)
    else:
        cam.rotation_euler = (radians(90), 0, 0)
    if name == 'side_x':
        cam.location = (-1.5, 0, (zmin+zmax)/2)
        cam.rotation_euler = (radians(90), 0, radians(90))
    if name == 'side_y':
        cam.location = (0, -1.5, (zmin+zmax)/2)
        cam.rotation_euler = (radians(90), 0, 0)
    if name == 'top':
        cam.location = (0, 0, 1.8)
        cam.rotation_euler = (0, 0, 0)
    path = os.path.join(outdir, f'stageA_{name}.png')
    scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print(f'[render] {path}')
