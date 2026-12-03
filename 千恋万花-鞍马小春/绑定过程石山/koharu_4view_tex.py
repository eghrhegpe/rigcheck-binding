"""带贴图的四视图渲染（EEVEE），用于判定交付件的正面方向（看脸，不看剪影）。"""
import bpy, os, sys
import numpy as np
from mathutils import Vector

ROOT = sys.argv[sys.argv.index("--") + 1:][0]
GLB = sys.argv[sys.argv.index("--") + 2:][0]
OUTDIR = sys.argv[sys.argv.index("--") + 3:][0]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, GLB))

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.display.shading.show_shadows = True
scene.display.shading.studio_light = "studio.sl"
scene.render.resolution_x = 700
scene.render.resolution_y = 700
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.9, 0.9, 0.9)

mesh = max((o for o in scene.objects if o.type == "MESH" and len(o.data.vertices) > 100),
           key=lambda o: len(o.data.vertices))
for o in scene.objects:
    o.hide_render = o.type != "MESH" or len(o.data.vertices) <= 100

co = np.empty(len(mesh.data.vertices) * 3)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
zmin, zmax = float(co[:, 2].min()), float(co[:, 2].max())
center = co[(co[:, 2] > zmin + 0.6 * (zmax - zmin))].mean(axis=0)

cam_data = bpy.data.cameras.new("C")
cam_data.type = "ORTHO"
cam_data.ortho_scale = (zmax - zmin) * 1.15
cam = bpy.data.objects.new("C", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
for tag, d in (("plusX", (1, 0, 0)), ("minusX", (-1, 0, 0)),
               ("plusY", (0, 1, 0)), ("minusY", (0, -1, 0))):
    cam.location = Vector(center) + Vector(d) * 4.0
    cam.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUTDIR, tag + ".png")
    bpy.ops.render.render(write_still=True)
print("DONE", OUTDIR)
