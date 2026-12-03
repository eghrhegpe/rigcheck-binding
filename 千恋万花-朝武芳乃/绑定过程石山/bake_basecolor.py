"""烘基础贴图：分区顶点色 × AO（2026-11-28）

朝武芳乃校服配色（三视图参考）：白衬衣 + 深蓝裙/领 + 棕发 + 肤色。
按 z 高度 + y 前后给顶点色，Emit 烘 tint、AO 烘阴影，CPU 相乘写回 2048 贴图。
不做表情/纹样（等正式画贴图），只求引擎里一眼是「穿校服的角色」。
用法：
  blender -b fangnai_rigged_mobile.blend --python bake_basecolor.py -- --out fangnai_rigged_tex.blend
"""
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = argv[argv.index("--out") + 1] if "--out" in argv else None
RES = 2048

ob = bpy.data.objects["fangnai_v1_fixed"]
me = ob.data
bpy.context.view_layer.objects.active = ob

# ---- 顶点色分区（z 高度 + y 前后粗分） ----
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
z = co.reshape(-1, 3)
zs, ys, xs = z[:, 2], z[:, 1], z[:, 0]

C_SKIN = (0.937, 0.804, 0.722)     # 肤
C_HAIR = (0.545, 0.427, 0.333)     # 浅棕发
C_SHIRT = (0.925, 0.925, 0.925)    # 白衬衣
C_SKIRT = (0.184, 0.239, 0.380)    # 深蓝裙/领
C_SHOE = (0.30, 0.30, 0.32)        # 深灰鞋袜
C_EYE = (0.10, 0.10, 0.12)         # 眼窝压暗（遮空洞）

vc = np.zeros((len(me.vertices), 4))
vc[:] = C_SHIRT + (1.0,)
head = zs > 0.78
vc[head & (zs > 0.86)] = C_HAIR + (1.0,)
vc[head & (zs <= 0.86) & (ys > 0.055)] = C_SKIN + (1.0,)          # 脸
eye = head & (zs > 0.86) & (zs < 0.93) & (np.abs(xs) > 0.018) & (np.abs(xs) < 0.06) & (ys > 0.06)
vc[eye] = C_EYE + (1.0,)                                          # 眼窝
vc[(zs > 0.40) & (zs < 0.56)] = C_SKIRT + (1.0,)                  # 裙
vc[zs < 0.40] = C_SKIN + (1.0,)                                   # 腿
vc[(zs < 0.16) & (zs > 0.03) & (np.abs(xs) < 0.11)] = C_SHOE + (1.0,)  # 袜鞋

layer = me.color_attributes.new(name="vc", type="FLOAT_COLOR", domain="POINT")
layer.data.foreach_set("color", vc.reshape(-1))
print("vertex colors set")

# ---- 材质：白体 + 顶点色进 Emission（供 Emit bake） ----
mat = me.materials[0] if me.materials else bpy.data.materials.new("fangnai_base")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
vcol = nt.nodes.new("ShaderNodeVertexColor")
vcol.layer_name = "vc"
nt.links.new(vcol.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.0
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
if me.materials:
    me.materials[0] = mat
else:
    me.materials.append(mat)

bpy.context.scene.render.engine = "CYCLES"
bpy.context.scene.cycles.samples = 16
bpy.context.scene.render.bake.use_selected_to_active = False

# bake target：Emission 走 active image node
img_tint = bpy.data.images.new("fangnai_tint", RES, RES)
img_ao = bpy.data.images.new("fangnai_ao", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
# bake 目标：image 节点设为 active 但【不连线】——连进 Surface 会让 Emit 烘到空图黑色
nt.nodes.active = uvnode
uvnode.select = True

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)

# 1) Emit = 顶点色
bpy.context.scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("tint baked")

# 2) AO
uvnode.image = img_ao
bpy.context.scene.cycles.bake_type = "AO"
bpy.ops.object.bake(type="AO", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("AO baked")

# ---- CPU 合成：tint × (0.55 + 0.45·ao) ----
buf_t = np.empty(RES * RES * 4, dtype=np.float32)
buf_a = np.empty(RES * RES * 4, dtype=np.float32)
img_tint.pixels.foreach_get(buf_t)
img_ao.pixels.foreach_get(buf_a)
tint = buf_t.reshape(-1, 4)
ao = buf_a.reshape(-1, 4)[:, :3].mean(axis=1)
tint[:, :3] *= (0.55 + 0.45 * ao)[:, None]
img_tint.pixels.foreach_set(tint.reshape(-1))
img_tint.pack()
print("final composed:", img_tint.name)

# ---- 挂回材质：Base Color = 合成图 ----
nt.links.remove(out.inputs["Surface"].links[0])
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], out.inputs["Surface"])

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("saved →", out_path)
