"""渲染交付 GLB 四方向正交视图（EEVEE），并临时把 refit 的 PBR basecolor 挂到它上面。
只渲染，不写仓库文件。
用法：blender -b --python koharu_chirality_glb_front.py -- <glb> <pbr_png> <outdir>
"""
import bpy, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); TEX = os.path.abspath(argv[1]); OUTDIR = os.path.abspath(argv[2])
os.makedirs(OUTDIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 700; scene.render.resolution_y = 1100
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("W"); scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.85, 0.85, 0.85, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new("S", "SUN"); sun.energy = 3.0
so = bpy.data.objects.new("S", sun); so.rotation_euler = (0.6, 0.2, 0.8)
scene.collection.objects.link(so)

img = None
if os.path.exists(TEX):
    img = bpy.data.images.load(TEX)
for m in bpy.data.materials:
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and img:
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

mesh = max((o for o in scene.objects if o.type == "MESH" and len(o.data.vertices) > 100),
           key=lambda o: len(o.data.vertices))
for o in scene.objects:
    o.hide_render = o.type != "MESH" or len(o.data.vertices) <= 100
co = np.empty(len(mesh.data.vertices) * 3)
mesh.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
mw = np.array(mesh.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
print("MESH", mesh.name, "BOUNDS", co.min(axis=0).round(6).tolist(), co.max(axis=0).round(6).tolist())
cx = float((co[:, 0].min() + co[:, 0].max()) / 2)
cy = float((co[:, 1].min() + co[:, 1].max()) / 2)
cz = float((co[:, 2].min() + co[:, 2].max()) / 2)
H = float(co[:, 2].max() - co[:, 2].min())
cam_data = bpy.data.cameras.new("C"); cam_data.type = "ORTHO"
cam_data.ortho_scale = H * 1.15; cam_data.clip_start = 0.01; cam_data.clip_end = H * 40
cam = bpy.data.objects.new("C", cam_data); scene.collection.objects.link(cam); scene.camera = cam
for tag, d in (("glb_posY", (0, 1, 0)), ("glb_negY", (0, -1, 0)),
               ("glb_posX", (1, 0, 0)), ("glb_negX", (-1, 0, 0))):
    fwd = Vector(d)
    cam.location = Vector((cx, cy, cz)) + fwd * H * 3
    cam.rotation_euler = (-fwd).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUTDIR, tag + ".png")
    bpy.ops.render.render(write_still=True)
print("DONE", OUTDIR)
