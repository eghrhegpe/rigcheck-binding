"""丛雨贴图版渲图目检：Workbench TEXTURE 模式渲 front/side/back 三张（2026-11-28）
用法: blender -b <tex.blend> --python render_tex_check.py -- --outdir <abs dir>
"""
import sys
import math
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = argv[argv.index("--outdir") + 1]

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.color_type = "TEXTURE"
sc.display.shading.light = "FLAT"
sc.render.resolution_x = 800
sc.render.resolution_y = 1000
sc.render.film_transparent = True

# 只留网格
ob = bpy.data.objects["congyu_body"]
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
ob.hide_render = False

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
target = Vector((0, 0, 0.50))

import os
for tag, pos in [("front", (0.0, -2.2, 0.52)), ("side", (2.2, 0.0, 0.52)), ("back", (0.0, 2.2, 0.52))]:
    cam.location = pos
    d = target - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"congyu_tex_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", tag)
