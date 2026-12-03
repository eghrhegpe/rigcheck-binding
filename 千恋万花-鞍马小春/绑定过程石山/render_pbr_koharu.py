"""render_pbr_koharu.py — 小春 PBR 预览渲三视图（PBR 材质需要灯，加世界光+太阳）
跑法：blender -b koharu_textured_pbr.blend --python .work/render_pbr_koharu.py
"""
import bpy, os
from mathutils import Vector

ob = bpy.data.objects["koharu_body"]
scene = bpy.context.scene

# 世界环境光
wl = bpy.data.worlds.new("wl")
wl.use_nodes = True
bg = wl.node_tree.nodes.get("Background")
bg.inputs["Strength"].default_value = 1.2
bg.inputs["Color"].default_value = (0.85, 0.85, 0.9, 1.0)
scene.world = wl

# 太阳（前上方）
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.0
sun.angle = 0.3
so = bpy.data.objects.new("sun", sun)
scene.collection.objects.link(so)
so.rotation_euler = (0.7, 0, 0.6)

# 填充光（背面弱一点，避免纯黑背）
fill = bpy.data.lights.new("fill", "SUN")
fill.energy = 1.5
fo = bpy.data.objects.new("fill", fill)
scene.collection.objects.link(fo)
fo.rotation_euler = (-0.5, 0, -2.5)

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 16

cam_data = bpy.data.cameras.new("pbr_cam")
outdir = os.path.abspath("千恋万花-鞍马小春/绑定成品")
for o in bpy.data.objects:
    o.hide_render = (o not in (ob, so, fo))
for tag, loc in [("front", (0.0, -2.6, 0.85)), ("side", (2.6, 0.0, 0.85)), ("back", (0.0, 2.6, 0.85))]:
    cam = bpy.data.objects.new("pbr_cam_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(outdir, f"pbr_prev_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[pbr_prev]", scene.render.filepath)
for o in bpy.data.objects:
    o.hide_render = False
