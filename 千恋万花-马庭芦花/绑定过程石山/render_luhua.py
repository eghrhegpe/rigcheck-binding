"""render_luhua.py — luhua 贴图预览：basecolor 挂 Emission 自发光渲三视图（无灯场景）"""
import bpy, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = os.path.abspath(argv[0]) if len(argv) > 0 else "."
imgname = argv[1] if len(argv) > 1 else "luhua_basecolor"
prefix = argv[2] if len(argv) > 2 else "lh_preview"
ob = bpy.data.objects["马庭芦花-v4"]
img = bpy.data.images[imgname]

mat = ob.data.materials[0]
nt = mat.node_tree
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.0
nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("pc_em")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
for tag, loc in [("front", (0.0, -2.2, 0.55)), ("side", (2.2, 0.0, 0.55)), ("back", (0.0, 2.2, 0.55))]:
    cam = bpy.data.objects.new("pc_em_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(outdir, f"{prefix}_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[lhpreview]", scene.render.filepath)
