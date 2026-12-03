"""pbr_koharu.py — 小春"自带 PBR 直用"验证（跳过立绘投影整条链）

前提（已核实）：koharu_animated.blend 的 koharu_body 29923 顶点 = obj原始模型/鞍马小春-和服.obj
  同一几何，自带生成端 UV（满幅 [0,1]）。obj旁有 PBR 全套真图：
  basecolor(4096², 95%非白,771色) / metallic / roughness / normal。
做法：把这4张图接进 body 材质 Principled BSDF 对应槽 → 导出 GLB → glb_gate 复核贴图是否进包。
零投影、零立绘、零碎岛——生成端贴图直用。

跑法（cwd = 仓库根）：
  blender -b 千恋万花-鞍马小春/绑定成品/koharu_animated.blend \
      --python 千恋万花-鞍马小春/.work/pbr_koharu.py -- \
      --out 千恋万花-鞍马小春/绑定成品/koharu_textured_pbr.blend
"""
import os, sys, bpy, numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT = os.path.abspath(opt("--out", "千恋万花-鞍马小春/绑定成品/koharu_textured_pbr.blend"))
SRC = os.path.abspath("千恋万花-鞍马小春/obj原始模型")
BASE = os.path.join(SRC, "texture_pbr_20250901.png")
NORM = os.path.join(SRC, "texture_pbr_20250901_normal.png")
METAL = os.path.join(SRC, "texture_pbr_20250901_metallic.png")
ROUGH = os.path.join(SRC, "texture_pbr_20250901_roughness.png")

def load_img(path, name, srgb):
    img = bpy.data.images.load(path)
    img.name = name
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    return img

ob = bpy.data.objects["koharu_body"]
me = ob.data
mat = me.materials[0]
nt = mat.node_tree
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

def tex(path, name, srgb):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = load_img(path, name, srgb)
    t.interpolation = "Linear"
    return t

tb = tex(BASE, "koharu_basecolor_pbr", True)
nn = tex(NORM, "koharu_normal_pbr", False)
tm = tex(METAL, "koharu_metallic_pbr", False)
tr = tex(ROUGH, "koharu_roughness_pbr", False)

# basecolor
nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
# metallic / roughness（灰度图 → 因子）
nt.links.new(tm.outputs["Color"], bsdf.inputs["Metallic"])
nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
# normal：Image → Normal Map 节点 → Normal 输入
nmn = nt.nodes.new("ShaderNodeNormalMap")
nmn.inputs["Strength"].default_value = 1.0
nt.links.new(nn.outputs["Color"], nmn.inputs["Color"])
nt.links.new(nmn.outputs["Normal"], bsdf.inputs["Normal"])
nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])

# pack 进 blend，防 GLB 导出丢图
for img in (tb.image, nn.image, tm.image, tr.image):
    img.pack()

# 预览渲三视图（emission 用 basecolor，无灯可见）
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("pbr_prev")
outdir = os.path.dirname(OUT)
for o in bpy.data.objects:
    o.hide_render = (o != ob)
from mathutils import Vector
for tag, loc in [("front", (0.0, -2.2, 0.85)), ("side", (2.2, 0.0, 0.85)), ("back", (0.0, 2.2, 0.85))]:
    cam = bpy.data.objects.new("pbr_prev_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(outdir, f"pbr_prev_{tag}.png")
    bpy.ops.render.render(write_still=True)

for o in bpy.data.objects:
    o.hide_render = False

# GLB 导出（骨架 + body + 贴图）
OUT_GLB = OUT.replace(".blend", ".glb")
sc = bpy.context.scene
sc.render.fps = 30
sc.frame_start = 1
sc.frame_end = 61
arm = [o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("Koharu_Rig")][0]
bpy.ops.wm.save_as_mainfile(filepath=OUT)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False,
    export_image_format="JPEG")
print("[pbr_koharu] saved", OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
