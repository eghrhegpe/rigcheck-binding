"""render_v2.py — matsuri_tex_v2.blend 预览：贴图挂 Emission 自发光渲三视图（无灯场景）"""
import bpy, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = os.path.abspath(argv[0])
imgname = argv[1] if len(argv) > 1 else "matsuri_basecolor_v2"
prefix = argv[2] if len(argv) > 2 else "v2"
ob = bpy.data.objects["Matsuri_Body"]
img = bpy.data.images[imgname]

mat = ob.data.materials[0]
nt = mat.node_tree
old_links = [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in nt.links]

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
cam_data = bpy.data.cameras.new("pc")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
for tag, loc in [("front", (0.0, 2.2, 0.55)), ("side", (2.2, 0.0, 0.55)), ("back", (0.0, -2.2, 0.55))]:
    cam = bpy.data.objects.new("pc_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(outdir, f"{prefix}_preview_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[v2preview]", scene.render.filepath)
