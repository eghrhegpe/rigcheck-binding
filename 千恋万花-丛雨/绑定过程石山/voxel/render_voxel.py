# -*- coding: utf-8 -*-
"""体素 GLB 三视图（Workbench VERTEX 颜色，直接看顶点色，不依赖材质）。
用法: blender -b --factory-startup -P render_voxel.py -- --in x.glb --outdir D:\abs\dir --tag cong
"""
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
A = {}
i = 0
while i < len(argv):
    if argv[i] in ("--in", "--outdir", "--tag"):
        A[argv[i][2:]] = argv[i + 1]; i += 2
    else:
        raise SystemExit("unknown " + argv[i])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(A["in"]))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
if not meshes:
    raise SystemExit("no mesh")
cat = bpy.data.collections.new("all")
bpy.context.scene.collection.children.link(cat)
for o in meshes:
    for c in list(o.users_collection):
        c.objects.unlink(o)
    cat.objects.link(o)

def bounds(objs):
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn[i], w[i]) for i in range(3)))
            mx = Vector((max(mx[i], w[i]) for i in range(3)))
    return mn, mx

mn, mx = bounds(meshes)
ctr = (mn + mx) / 2
size = max((mx - mn).x, (mx - mn).y, (mx - mn).z)
print("DBG bbox", tuple(round(v,3) for v in mn), tuple(round(v,3) for v in mx))

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"
sh.studio_light = "Default"
sh.color_type = "VERTEX"
sh.show_shadows = True
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.curvature_ridge_factor = 1.0
sh.curvature_valley_factor = 1.0
sc.display.render_aa = "8"
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new("W")
sc.world.color = (0.22, 0.24, 0.27)
sc.render.resolution_x, sc.render.resolution_y = 700, 900

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = size * 1.15
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

views = {
    "front": Vector((0, -1, 0)),
    "right": Vector((1, 0, 0)),
    "three": Vector((0.75, -0.75, 0.18)).normalized(),
    "back": Vector((0, 1, 0)),
}
outdir = os.path.abspath(A["outdir"]); os.makedirs(outdir, exist_ok=True)
tag = A.get("tag", "voxel")
for name, d in views.items():
    cam.location = ctr + d * (size * 3)
    dirv = (ctr - cam.location).normalized()
    cam.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"{tag}_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath)
