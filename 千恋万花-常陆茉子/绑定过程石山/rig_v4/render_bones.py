"""render_bones.py v2 — metarig 骨线叠加渲染。

v1 教训：
  1) 断连（use_connect=False）后 object 模式 data.bones 返回未解析的 parent-local 值
     （connect 子骨存 (0,0,0)）——必须进 edit 模式读 edit_bones 画骨线。
  2) 相机旋转公式 Rx(90)+Rz(psi)，psi 从 +Y 起算：front psi=0，side(从-X看) psi=-90。

跑法（cwd = 资产根）：
  blender -b -P 千恋万花-常陆茉子\\.work\\rig_v4\\render_bones.py -- --blend <blend> \
      --outdir <绝对路径> [--views front,side,back]
"""
import bpy
import math
import sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND = argv[argv.index("--blend") + 1]
OUTDIR = argv[argv.index("--outdir") + 1]
VIEWS = (argv[argv.index("--views") + 1].split(",") if "--views" in argv
         else ["front", "side"])

bpy.ops.wm.open_mainfile(filepath=BLEND)
meta = bpy.data.objects["Matsuri_Metarig"]
mesh = bpy.data.objects["Matsuri_Body"]

# ---- 骨线：从 edit_bones 读（object 模式对断连骨不可信）----
bpy.context.view_layer.objects.active = meta
bpy.ops.object.mode_set(mode="EDIT")
import bmesh
bm = bmesh.new()
n = 0
for b in meta.data.edit_bones:
    h, t = b.head.copy(), b.tail.copy()
    d = t - h
    L = d.length
    if L < 1e-4:
        continue
    r = min(0.0035, L * 0.18)
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=6,
                                radius1=r, radius2=r * 0.4, depth=L)
    verts = ret["verts"]
    quat = Vector((0, 0, 1)).rotation_difference(d.normalized())
    M = Matrix.Translation((h + t) / 2) @ quat.to_matrix().to_4x4()
    for v in verts:
        v.co = M @ v.co
    n += 1
bpy.ops.object.mode_set(mode="OBJECT")
me = bpy.data.meshes.new("BoneVis")
bm.to_mesh(me)
bm.free()
bo = bpy.data.objects.new("BoneVis", me)
bpy.context.scene.collection.objects.link(bo)
mat = bpy.data.materials.new("BoneRed")
mat.diffuse_color = (1.0, 0.05, 0.05, 1)
me.materials.append(mat)
print(f"[bones] drew {n} cylinders from edit_bones")

# ---- workbench ----
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "TEXTURE"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.background_type = "VIEWPORT"
sh.background_color = (0.13, 0.13, 0.15)
scene.display.render_aa = "16"
scene.render.resolution_x = 700
scene.render.resolution_y = 900
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

lo = Vector((1e9,) * 3)
hi = Vector((-1e9,) * 3)
bpy.context.view_layer.update()
for ob in (mesh, bo):
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        for i in range(3):
            lo[i] = min(lo[i], w[i])
            hi[i] = max(hi[i], w[i])
center = (lo + hi) / 2
size = hi - lo
radius = max(size.x, size.y, size.z) * 0.62

# 视线方向 d（水平），相机在 -d 侧。Rx(90) 看向 +Y；Rz(psi) 把 +Y 转到 (-sin psi, cos psi, 0)
# 角色朝 +Y：front 相机必须在 +Y 侧看向 -Y（v1 把 front/back 弄反了）
PSI = {"front": math.pi,      # 相机在 +Y，看向 -Y（角色正面）
       "back": 0.0,           # 相机在 -Y
       "side": -math.pi / 2}  # 相机在 -X，看向 +X
# 网格遮挡内部骨线 → 每个视角出两张：叠加 + 裸骨（隐藏网格）
for vname in VIEWS:
    psi = PSI[vname]
    d = Vector((-math.sin(psi), math.cos(psi), 0.0))
    cam.location = center - d * 3.0
    cam.rotation_euler = (math.radians(90), 0, psi)
    cam_data.ortho_scale = radius * 2.1
    for tag, hide_body in (("overlay", False), ("skeleton", True)):
        mesh.hide_render = hide_body
        scene.render.filepath = f"{OUTDIR}/bones_{vname}_{tag}.png"
        bpy.ops.render.render(write_still=True)
        print(f"[render] {vname}/{tag} -> {scene.render.filepath}")
