"""tex_luhua.py — 芦花 S5：零 UV 和服件 → Smart UV + z 带分区顶点色 + Emit×AO 烘 2048（104 号管线）

跑在 luhua_animated.blend 上（动画 NLA 保留），出 luhua_textured_v3.blend/.glb。
朝向：脸朝 -Y（z 带/朝向实测见 stageA 报告与本轮 bbox 量读），茉子模板的 face 规则 y 翻号。
配色（马庭芦花_T姿势_front.png 实测 sRGB）：
  玫瑰紫长发 / 粉花夹、粉条纹和领、白绿衬衣+绿系带、黄羽织（白花纹→取黄底）、
  深青绿长裙（荷叶边）、肤腿、棕色系带短靴。
z 带（身高 1.0m 实测）：发 0.80+ / 脸 0.78-0.90 / 上身 0.60-0.80 / 袖 0.55-0.75 |x|>0.15 /
  裙 0.35-0.55 / 腿肤 0.25-0.35 / 靴 ≤0.25。

跑法（cwd = 仓库根）：
  blender -b 千恋万花-马庭芦花/绑定成品/luhua_animated.blend \
      --python 千恋万花-马庭芦花/.work/tex_luhua.py -- \
      --out 千恋万花-马庭芦花/绑定成品/luhua_textured_v3.blend \
      --glb 千恋万花-马庭芦花/绑定成品/luhua_textured_v3.glb \
      --outdir 千恋万花-马庭芦花/.work
"""
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT_BLEND = os.path.abspath(opt("--out", "绑定成品/luhua_textured_v3.blend"))
OUT_GLB = os.path.abspath(opt("--glb", "绑定成品/luhua_textured_v3.glb"))
OUTDIR = os.path.abspath(opt("--outdir", ".work"))
RES = 2048

ob = bpy.data.objects["马庭芦花-v4"]
me = ob.data
arm = bpy.data.objects["RIG-Luhua_Rig_V1"]
sc = bpy.context.scene
FPS = 30

# ---------- Smart UV（104 号同款：66°/岛距 0.02） ----------
if not me.uv_layers:
    me.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("[tex_lh] smart_uv done")
else:
    print("[tex_lh] uv exists, keep")

# ---------- 顶点色分区 ----------
def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def col(rgb):
    return np.append(srgb2lin(rgb), 1.0)   # → RGBA

C_HAIR   = col((0.48, 0.24, 0.35))        # 玫瑰紫发（v1 偏粉，加深）
C_HAIR2  = col((0.63, 0.36, 0.46))        # 发梢稍亮
C_FLAKE  = col((0.85, 0.50, 0.60))        # 粉花夹
C_SKIN   = col((0.93, 0.80, 0.72))
C_EYE    = col((0.20, 0.55, 0.35))
C_MOUTH  = col((0.60, 0.30, 0.30))
C_YEL    = col((0.92, 0.80, 0.42))        # 黄羽织（白花纹取黄底）
C_PINK   = col((0.87, 0.55, 0.62))        # 条纹和领
C_SHIRT  = col((0.93, 0.93, 0.90))        # 衬衣
C_RIBBON = col((0.30, 0.52, 0.45))        # 绿系带
C_SKIRT  = col((0.20, 0.40, 0.34))        # 深青绿长裙
C_BOOT   = col((0.35, 0.22, 0.18))        # 棕靴

co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
p = co.reshape(-1, 3)
x, y, z = p[:, 0], p[:, 1], p[:, 2]
vc = np.zeros((len(me.vertices), 4))
vc[:] = C_SKIRT               # 默认：长裙色兜底

# 头发（脸朝 -Y；垂在胸前/身后的长辫都走 y 判据）
head = z > 0.80
vc[head] = C_HAIR
vc[(z > 0.80) & (z < 0.88)] = C_HAIR2
# 长辫/后发改走下面 torso 块后的 braid/后发 规则（旧 longhair 中央列过宽，v1 染坏上身的教训）
# 脸（-Y 朝）
face = (z > 0.78) & (z < 0.90) & (y < -0.040) & (np.abs(x) < 0.062)
vc[face] = C_SKIN
# 刘海压回
vc[(z >= 0.885) & (z < 0.965) & (y < -0.045) & (np.abs(x) < 0.075)] = C_HAIR
# 眼 / 嘴（写在刘海之后；眼带收窄避免糊成绿面具——立绘眼位在中下部）
eye = (z > 0.825) & (z < 0.862) & (y < -0.058) & (np.abs(x) > 0.015) & (np.abs(x) < 0.055)
vc[eye] = C_EYE
vc[(z > 0.805) & (z < 0.835) & (y < -0.060) & (np.abs(x) < 0.020)] = C_MOUTH

# 上身（立绘核对：黄羽织=大袖+中央前襟；前中开口露衬衣+绿系带；领口粉条纹和领 V 字）
torso = (~head) & (z > 0.55) & (z < 0.80)
vc[torso] = C_YEL
# 粉条纹和领（绕颈 V 字，肩颈两侧到胸前）
vc[(z > 0.71) & (z < 0.80) & (np.abs(x) < 0.095) & (y < -0.02)] = C_PINK
# 衬衣（前中开口一竖条）
vc[(z > 0.55) & (z < 0.76) & (np.abs(x) < 0.050) & (y < -0.035)] = C_SHIRT
# 绿系带（胸前蝴蝶结，中心）
vc[(z > 0.60) & (z < 0.72) & (np.abs(x) < 0.035) & (y < -0.05)] = C_RIBBON
# 手（袖尖以外）
vc[(np.abs(x) > 0.285) & (z < 0.80)] = C_SKIN
# 后发（齐肩 bob 只在颈后两侧到肩；背中缝/背板归羽织黄——v3 背板整条误染教训）
vc[(~head) & (z > 0.72) & (z < 0.85) & (y > 0.02) & (np.abs(x) > 0.028) & (np.abs(x) < 0.095)] = C_HAIR
# 长辫（两侧垂**前胸**，玫瑰紫；中央前襟 |x|<0.045 不碰，压在羽织/和领上；背面归羽织黄）
braid = (~head) & (z > 0.50) & (np.abs(x) >= 0.045) & (np.abs(x) < 0.125) & (y < -0.02)
vc[braid] = C_HAIR
# 花夹（辫根两侧，写在辫子之后才不被压；只在前侧）
vc[(z > 0.70) & (z < 0.80) & (np.abs(x) > 0.060) & (np.abs(x) < 0.115) & (y < -0.02)] = C_FLAKE
# 下巴/嘴重断（torso 块把 z 0.78-0.80 脸底段压成衣色）
vc[(z > 0.78) & (z < 0.84) & (y < -0.045) & (np.abs(x) < 0.050)] = C_SKIN
vc[(z > 0.805) & (z < 0.835) & (y < -0.060) & (np.abs(x) < 0.020)] = C_MOUTH

# 腿 / 靴
vc[(z <= 0.35) & (z > 0.25)] = C_SKIN
vc[z <= 0.25] = C_BOOT

for old in list(me.color_attributes):
    me.color_attributes.remove(old)
layer = me.color_attributes.new(name="vc", type="FLOAT_COLOR", domain="POINT")
layer.data.foreach_set("color", vc.reshape(-1))
print("[tex_lh] vc set")

# ---------- 材质：顶点色 → Emission → Emit 烘焙 ----------
mat = me.materials[0]
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
vcol = nt.nodes.new("ShaderNodeVertexColor")
vcol.layer_name = "vc"
nt.links.new(vcol.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.0
nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])

scene = sc
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.device = "CPU"
scene.render.bake.use_selected_to_active = False

img_tint = bpy.data.images.new("luhua_tint", RES, RES)
img_ao = bpy.data.images.new("luhua_ao", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode
uvnode.select = True

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] tint done")
uvnode.image = img_ao
scene.cycles.bake_type = "AO"
bpy.ops.object.bake(type="AO", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] AO done")

buf_t = np.empty(RES * RES * 4, dtype=np.float32)
buf_a = np.empty(RES * RES * 4, dtype=np.float32)
img_tint.pixels.foreach_get(buf_t)
img_ao.pixels.foreach_get(buf_a)
tint = buf_t.reshape(-1, 4)
ao = buf_a.reshape(-1, 4)[:, :3].mean(axis=1)
tint[:, :3] *= (0.55 + 0.45 * ao)[:, None]
img_tint.name = "luhua_basecolor"
img_tint.colorspace_settings.name = "sRGB"
img_tint.pixels.foreach_set(tint.reshape(-1))
img_tint.pack()
print("[compose] packed")

# 挂回材质：Base Color = 合成图
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
tex.interpolation = "Linear"
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], outn.inputs["Surface"])

# ---------- 预览（自发光渲 front/side/back） ----------
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("pc_lh")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
for tag, loc in [("front", (0.0, -2.2, 0.55)), ("side", (2.2, 0.0, 0.55)),
                 ("back", (0.0, 2.2, 0.55))]:
    cam = bpy.data.objects.new("pc_lh_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"tex_preview_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[preview]", scene.render.filepath)
for o in bpy.data.objects:
    o.hide_render = False

# ---------- 保存 + 导出（带动画） ----------
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = 61
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("[tex_lh] saved ->", OUT_BLEND, OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
