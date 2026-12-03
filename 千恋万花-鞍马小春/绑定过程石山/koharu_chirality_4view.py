"""渲染 refit OBJ 带贴图四视图（EEVEE），手动 look-at，up=(0,0,1)。
用途：鞍马小春 手性取证。只渲染，不改输入文件。
用法：blender -b --python koharu_chirality_4view.py -- <obj路径> <mtl目录> <outdir>
"""
import bpy, os, sys
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
OBJ = os.path.abspath(argv[0])
MTLDIR = os.path.abspath(argv[1])
OUTDIR = os.path.abspath(argv[2])
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=OBJ)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 700
scene.render.resolution_y = 1100
scene.render.film_transparent = False

scene.world = bpy.data.worlds.new("W")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.85, 0.85, 0.85, 1)
bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new("S", "SUN")
sun.energy = 3.0
sunobj = bpy.data.objects.new("S", sun)
sunobj.rotation_euler = (0.6, 0.2, 0.8)
scene.collection.objects.link(sunobj)

for m in bpy.data.materials:
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        continue
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = None
    for f in sorted(os.listdir(MTLDIR)):
        if f.lower().endswith(".png") and "normal" not in f.lower() \
           and "rough" not in f.lower() and "metal" not in f.lower() \
           and "metallic" not in f.lower() and "ao" not in f.lower():
            img = bpy.data.images.load(os.path.join(MTLDIR, f))
            break
    if img:
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

mesh = max((o for o in scene.objects if o.type == "MESH" and len(o.data.vertices) > 100),
           key=lambda o: len(o.data.vertices))
for o in scene.objects:
    o.hide_render = o.type != "MESH" or len(o.data.vertices) <= 100

co = np.empty(len(mesh.data.vertices) * 3)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
mw = np.array(mesh.matrix_world)
co = co @ mw[:3, :3].T + mw[:3, 3]
xmin, xmax = float(co[:, 0].min()), float(co[:, 0].max())
ymin, ymax = float(co[:, 1].min()), float(co[:, 1].max())
zmin, zmax = float(co[:, 2].min()), float(co[:, 2].max())
center = Vector(((xmin + xmax) / 2, (ymin + ymax) / 2, (zmin + zmax) / 2))
height = zmax - zmin
print("BOUNDS", co.min(axis=0).tolist(), co.max(axis=0).tolist())

cam_data = bpy.data.cameras.new("C")
cam_data.type = "ORTHO"
cam_data.ortho_scale = height * 1.15
cam_data.clip_start = 0.01
cam_data.clip_end = height * 40
cam = bpy.data.objects.new("C", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def look_at(eye, target, up=(0, 0, 1)):
    # -Z 指向目标，物体 Y 轴朝世界 Z（画面向上）
    fwd = (target - eye).normalized()
    cam.location = eye
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()

views = (
    ("front_posY", Vector((0, 1, 0))),   # 相机在 +Y 看 -Y
    ("back_negY", Vector((0, -1, 0))),    # 相机在 -Y 看 +Y
    ("left_posX", Vector((1, 0, 0))),     # 相机在 +X 看 -X
    ("right_negX", Vector((-1, 0, 0))),   # 相机在 -X 看 +X
)
for tag, d in views:
    look_at(center + d * height * 3, center)
    scene.render.filepath = os.path.join(OUTDIR, tag + ".png")
    bpy.ops.render.render(write_still=True)
print("DONE", OUTDIR)
