"""render_pbr_anim.py — 小春 PBR + walk 中间帧（验证贴图随蒙皮不撕裂）
跑法：blender -b koharu_textured_pbr.blend --python .work/render_pbr_anim.py -- walk|idle
"""
import bpy, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
act_name = argv[0] if argv else "walk_cycle"

ob = bpy.data.objects["koharu_body"]
arm = [o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("Koharu_Rig")][0]
scene = bpy.context.scene

# 应用动作到 arm
if arm.animation_data is None:
    arm.animation_data_create()
act = bpy.data.actions.get(act_name)
arm.animation_data.action = act
print(f"[anim] assigned {act_name}")

# 灯（同 render_pbr_koharu）
wl = bpy.data.worlds.new("wl")
wl.use_nodes = True
bg = wl.node_tree.nodes.get("Background")
bg.inputs["Strength"].default_value = 1.2
bg.inputs["Color"].default_value = (0.85, 0.85, 0.9, 1.0)
scene.world = wl
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.0
so = bpy.data.objects.new("sun", sun); scene.collection.objects.link(so)
so.rotation_euler = (0.7, 0, 0.6)
fill = bpy.data.lights.new("fill", "SUN"); fill.energy = 1.5
fo = bpy.data.objects.new("fill", fill); scene.collection.objects.link(fo)
fo.rotation_euler = (-0.5, 0, -2.5)

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 16
cam_data = bpy.data.cameras.new("pbr_cam")
outdir = os.path.abspath("千恋万花-鞍马小春/绑定成品")
for o in bpy.data.objects:
    o.hide_render = (o not in (ob, so, fo))
# 渲 walk 的 4 个关键帧（起/中/末/回）
frames = [1, 15, 30, 45] if act_name == "walk_cycle" else [1, 30, 60, 90]
cam_loc = (0.0, -2.6, 0.85)
cam = bpy.data.objects.new("pbr_cam", cam_data)
scene.collection.objects.link(cam)
cam.location = cam_loc
cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x = 512
scene.render.resolution_y = 768
imgs = []
for f in frames:
    scene.frame_set(f)
    fp = os.path.join(outdir, f"pbr_anim_{act_name}_f{f:03d}.png")
    scene.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("[anim_preview]", fp)
    imgs.append(fp)
for o in bpy.data.objects:
    o.hide_render = False
# 拼一张 2×2
from PIL import Image
ims = [Image.open(p) for p in imgs]
W, H = ims[0].size
grid = Image.new("RGB", (W*2+10, H*2+10), (30,30,30))
for i, im in enumerate(ims):
    grid.paste(im, ((i%2)*(W+10), (i//2)*(H+10)))
out = os.path.join(outdir, f"pbr_anim_{act_name}_grid.png")
grid.save(out)
print("[grid]", out)
