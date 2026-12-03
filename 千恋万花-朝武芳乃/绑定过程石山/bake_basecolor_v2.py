"""底色 v2：按立绘 avad.png 校正配色（2026-11-28）
v1 错误：棕发/深蓝裙/肤色腿——立绘实为银发/青绿水手服/灰裤袜/棕鞋/白围裙。
 在 v1 基础上只改分区颜色，烘法（Emit+AO, 2048px）不变。
用法: blender -b fangnai_rigged_mobile.blend --python bake_basecolor_v2.py -- --out fangnai_rigged_tex2.blend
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

co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
zs, ys, xs = P[:, 2], P[:, 1], P[:, 0]

# ---- 立绘配色 ----
C_SKIN  = (0.937, 0.804, 0.722)   # 脸/手
C_HAIR  = (0.92, 0.92, 0.93)      # 银白（略带冷灰）
C_HAIRS = (0.75, 0.76, 0.78)      # 银发阴影侧
C_TEAL  = (0.22, 0.38, 0.40)      # 青绿 水手服/裙
C_TEALD = (0.16, 0.30, 0.32)      # 青绿暗部（裙下摆）
C_WHITE = (0.93, 0.93, 0.92)      # 白衬衣/围裙/水手领
C_TIGHT = (0.55, 0.53, 0.52)      # 灰裤袜
C_SHOE  = (0.42, 0.28, 0.18)      # 棕鞋
C_EYE   = (0.25, 0.30, 0.45)      # 眼部基调（蓝紫，正式画贴图再细描）
C_RIB   = (0.75, 0.78, 0.85)      # 头饰浅蓝

vc = np.zeros((len(P), 4))
# 默认：皮肤（脸/手，头部前侧）
head = zs > 0.78
vc[:] = C_TEAL + (1.0,)                      # 身体主体 = 青绿外套
vc[head & (zs <= 0.87) & (ys > 0.05)] = C_SKIN + (1.0,)   # 脸
vc[head & (zs > 0.87)] = C_HAIR + (1.0,)     # 银发
vc[(zs > 0.80) & (zs < 0.87) & (np.abs(xs) > 0.10)] = C_HAIRS + (1.0,)  # 侧发暗部
# 眼部
eye = head & (zs > 0.86) & (zs < 0.93) & (np.abs(xs) > 0.018) & (np.abs(xs) < 0.06) & (ys > 0.06)
vc[eye] = C_EYE + (1.0,)
# 水手领（肩上方一圈白）
vc[(zs > 0.62) & (zs < 0.72) & (np.abs(xs) < 0.12)] = C_WHITE + (1.0,)
# 裙 = 青绿（下半身 0.35-0.55），裙下摆更暗
vc[(zs > 0.35) & (zs < 0.56)] = C_TEAL + (1.0,)
vc[(zs > 0.35) & (zs < 0.40)] = C_TEALD + (1.0,)
# 围裙白（裙前方 y 靠正前 + 躯干前白）
vc[(zs > 0.40) & (zs < 0.62) & (ys > 0.10) & (np.abs(xs) < 0.14)] = C_WHITE + (1.0,)
vc[(zs > 0.55) & (zs < 0.62) & (np.abs(xs) < 0.16)] = C_WHITE + (1.0,)  # 上衣下摆白
# 腿 = 灰裤袜
vc[zs < 0.40] = C_TIGHT + (1.0,)
vc[(zs < 0.40) & (zs > 0.30) & (np.abs(xs) > 0.05)] = C_SKIN + (1.0,)   # 大腿上段露肤（绝对领域）
# 鞋
vc[(zs < 0.06) & (zs > 0.0)] = C_SHOE + (1.0,)
# 头饰
vc[(zs > 0.97) & (ys > 0)] = C_RIB + (1.0,)

layer = me.color_attributes.new(name="vc", type="FLOAT_COLOR", domain="POINT")
layer.data.foreach_set("color", vc.reshape(-1))
print("vertex colors v2 set")

# ---- 材质与烘法同 v1 ----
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

img_tint = bpy.data.images.new("fangnai_tint_v2", RES, RES)
img_ao = bpy.data.images.new("fangnai_ao_v2", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode
uvnode.select = True

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)

bpy.context.scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("tint baked")
uvnode.image = img_ao
bpy.context.scene.cycles.bake_type = "AO"
bpy.ops.object.bake(type="AO", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("AO baked")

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

nt.links.remove(out.inputs["Surface"].links[0])
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], out.inputs["Surface"])

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("saved →", out_path)
