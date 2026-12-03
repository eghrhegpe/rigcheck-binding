# 对齐测试：把忍者件按 ±90° Z 旋转 + 平移 映到骨架站位，渲三视角 + 脊柱落位对照
# 用法：blender -b --factory-startup --python 本脚本 -- <stageA.blend> <outdir>
import sys, os, math
from pathlib import Path
import bpy

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <stageA.blend> <outdir>')
    sys.exit(2)
blend_path, outdir = args
bpy.ops.wm.open_mainfile(filepath=blend_path)

ninja = bpy.data.objects['Ninja_v4_Body']
arm = bpy.data.objects['Matsuri_Rig']
scene = bpy.context.scene

# DEF 骨线段网格（脊柱 + 四肢主干）
seg_data = []
seg_verts = []
for b in arm.data.bones:
    if not b.name.startswith('DEF-'):
        continue
    i0 = len(seg_verts)
    seg_verts.append(b.head_local[:])
    seg_verts.append(b.tail_local[:])
    seg_data.append((i0, i0 + 1))
skel_me = bpy.data.meshes.new('DEF_overlay')
skel_me.from_pydata(seg_verts, seg_data, [])
skel = bpy.data.objects.new('DEF_overlay', skel_me)
skel.matrix_world = arm.matrix_world
scene.collection.objects.link(skel)
for o in bpy.data.objects:
    if o.name.startswith('WGT-'):
        o.hide_render = True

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
skel.display_type = 'WIRE'
ninja.display_type = 'SOLID'

zmax = max(v.co.z for v in ninja.data.vertices)
zmin = min(v.co.z for v in ninja.data.vertices)

# 两个候选变换（脚对到 ±5mm，区别在左右映射与朝向）
# 旋转 + 平移（世界系）
CANDS = {
    'rot+90':  dict(deg=90,  tx=0.050, ty=-0.178),
    'rot-90':  dict(deg=-90, tx=0.048, ty=0.018),
}

def apply_xform(o, deg, tx, ty):
    o.rotation_euler = (0, 0, math.radians(deg))
    o.location = (tx, ty, 0.0)

def render_view(name, deg, tx, ty, outdir, axis):
    apply_xform(ninja, deg, tx, ty)
    cam = bpy.data.objects.get('cam')
    if cam is None:
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        scene.collection.objects.link(cam)
    cd = cam.data
    scene.camera = cam
    midz = (zmin + zmax) / 2
    if axis == 'front':
        # 前视：相机在 -y 侧朝 +y 看，见 XZ 面 → 看两腿沿 X 分布对没对上骨架腿骨
        cam.location = (0.05, -1.4, midz)
        cam.rotation_euler = (math.radians(90), 0, 0)
    elif axis == 'side':
        # 侧视：相机在 -x 侧朝 +x 看，见 YZ 面 → 看姿态
        cam.location = (-1.4, 0.0, midz)
        cam.rotation_euler = (math.radians(90), 0, math.radians(90))
    cd.type = 'PERSP'
    cd.lens = 80
    scene.render.resolution_x = 700
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = 'PNG'
    path = os.path.abspath(os.path.join(outdir, f'align_{name}_{axis}.png'))
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f'[align] {name} {axis}: {path}')

try:
    os.makedirs(outdir)
except FileExistsError:
    pass

# 渲两个候选的前视 + 侧视
for name, c in CANDS.items():
    render_view(name, c['deg'], c['tx'], c['ty'], outdir, 'front')
    render_view(name, c['deg'], c['tx'], c['ty'], outdir, 'side')

# 脊柱落位数值对照（旋转平移后 DEF-spine 落进哪个壳）
print('\n脊柱落位对照：')
for name, c in CANDS.items():
    apply_xform(ninja, c['deg'], c['tx'], c['ty'])
    bpy.context.view_layer.update()
    # DEF-spine 头/尾（世界）
    mw = arm.matrix_world
    sp = arm.data.bones['DEF-spine']
    h = mw @ sp.head_local
    t = mw @ sp.tail_local
    # 忍者躯干壳 #10 质心（本地），变换到世界
    import json
    d = json.load(open(Path(__file__).parent / 'shells_pre.json', encoding='utf-8'))
    s10 = next(s for s in d['shells'] if s['id'] == 10)
    cc = s10['centroid']
    # 变换 cc：先平移再旋转（与 ninja 对象变换一致：loc + rotZ）
    r = math.radians(c['deg'])
    cx = cc[0]*math.cos(r) - cc[1]*math.sin(r) + c['tx']
    cy = cc[0]*math.sin(r) + cc[1]*math.cos(r) + c['ty']
    cz = cc[2]
    dh = math.sqrt((h[0]-cx)**2 + (h[1]-cy)**2 + (h[2]-cz)**2)
    print(f'{name}: 躯干壳#10 质心→世界 ({cx:.3f},{cy:.3f},{cz:.3f}) vs DEF-spine head ({h[0]:.3f},{h[1]:.3f},{h[2]:.3f})  水平距 {dh*1000:.0f}mm')
    apply_xform(ninja, 0, 0, 0)
