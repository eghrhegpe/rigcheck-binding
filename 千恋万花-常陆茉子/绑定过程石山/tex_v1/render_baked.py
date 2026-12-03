"""render_baked.py — 烘完整体渲 front/back 一眼（EEVEE，验证贴图挂载与 UV 对齐）"""
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = argv[argv.index("--outdir") + 1]

ob = bpy.data.objects["Matsuri_Body"]
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8

# 太阳光，让 basecolor 看得见
sun_data = bpy.data.lights.new("key", "SUN")
sun_data.energy = 3.0
sun = bpy.data.objects.new("key", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (Vector((0.3, 0.5, 1.0)).to_track_quat("Z", "Y")).to_euler()

cam_data = bpy.data.cameras.new("cam")
for tag, loc in [("baked_front", (0.0, 2.2, 0.55)), ("baked_back", (0.0, -2.2, 0.55))]:
    cam = bpy.data.objects.new(tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    for o in bpy.data.objects:
        o.hide_render = (o != ob and o.type != "LIGHT")
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(outdir, f"{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[render]", scene.render.filepath)
