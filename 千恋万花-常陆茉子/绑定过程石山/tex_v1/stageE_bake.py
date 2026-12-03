"""stageE_bake.py — 顶点色分区 →（可选目视预览）→ Emit tint × AO 烘 2048 basecolor

常陆茉子校服配色（常陆茉子-校服-Tpose-正面.png 实测）：
  深棕长发+金色发带/侧穗、绿眼、白衬衣、深青水手领、红蝴蝶结、
  深青外套(白袖口)、深青花纹裙+白荷叶边、黑短裤、白堆堆袜、棕鞋。
坐标：身高 1.0m，脸朝 +y，臂展 |x|max 0.305（A-pose，手在 z~0.52）。

跑法（cwd = 仓库根）：
  # 1) 目视预览（分区顶点色 EEVEE 渲 front/side，不烘焙）
  blender -b .work/tex_v1/matsuri_tex.blend --python .work/tex_v1/stageE_bake.py -- \
      --preview --outdir .work/tex_v1
  # 2) 正式烘焙
  blender -b .work/tex_v1/matsuri_tex.blend --python .work/tex_v1/stageE_bake.py -- \
      --out .work/tex_v1/matsuri_tex_baked.blend
"""
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name):
    return argv[argv.index(name) + 1] if name in argv else None
out_path = opt("--out")
preview = "--preview" in argv
outdir = opt("--outdir") or "."
RES = 2048

ob = bpy.data.objects["Matsuri_Body"]
me = ob.data
bpy.context.view_layer.objects.active = ob

co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
p = co.reshape(-1, 3)
x, y, z = p[:, 0], p[:, 1], p[:, 2]

# ---------- 颜色（linear 近似，芳乃同法） ----------
C_SKIN  = (0.80, 0.55, 0.44)         # linear 值：sRGB 后约 (0.90,0.77,0.70)；芳乃的 0.937 直接当 linear 会白成面具
C_HAIR  = (0.085, 0.055, 0.038)      # 深棕黑
C_HAIR2 = (0.150, 0.100, 0.062)      # 发梢稍亮
C_GOLD  = (0.75, 0.55, 0.16)         # 发带/侧穗
C_EYE   = (0.05, 0.30, 0.16)         # 绿眼
C_WHITE = (0.90, 0.90, 0.88)         # 衬衣/袖口/荷叶边/袜
C_TEAL  = (0.075, 0.135, 0.145)      # 水手领/外套/裙（深青）
C_TEAL2 = (0.105, 0.180, 0.185)      # 裙花纹稍亮
C_RED   = (0.55, 0.045, 0.06)        # 蝴蝶结
C_BLACK = (0.045, 0.045, 0.05)       # 短裤
C_SHOE  = (0.22, 0.13, 0.08)         # 棕鞋
C_MOUTH = (0.45, 0.15, 0.15)

vc = np.zeros((len(me.vertices), 4))
vc[:] = C_TEAL + (1.0,)              # 默认：全身校服色兜底

# --- 头（z>0.78）---
# 顺序=优先级：全头头发 → 脸肤 → 刘海压回 → 眼/嘴（预览实测：眼睛带偏高会浮在刘海上）
head = z > 0.78
vc[head] = C_HAIR + (1.0,)
vc[head & (z < 0.86)] = C_HAIR2 + (1.0,)          # 披到肩背的发尾稍亮
face = head & (z < 0.90) & (z > 0.78) & (y > 0.040) & (np.abs(x) < 0.062)
vc[face] = C_SKIN + (1.0,)
# 刘海：额头前垂发（眼睛以上）压回发色
vc[head & (z >= 0.885) & (z < 0.965) & (y > 0.045) & (np.abs(x) < 0.075)] = C_HAIR + (1.0,)
# 呆毛：头顶细丝（z>0.965 且很靠前很窄）保持发色，别被发带规则染金
# 长发垂背/胸前：外套后面被头发盖住的部分
longhair = (~head) & (z > 0.60) & ((y < -0.045) | ((y > 0.055) & (np.abs(x) > 0.055) & (np.abs(x) < 0.115))) & (np.abs(x) < 0.135)
vc[longhair] = C_HAIR + (1.0,)
# 金发带（额上一圈，避开呆毛 z>0.96）+ 侧穗
vc[head & (z > 0.945) & (z < 0.965) & (y > 0.02) & (np.abs(x) < 0.07)] = C_GOLD + (1.0,)
vc[head & (z > 0.80) & (z < 0.90) & (np.abs(x) > 0.085) & (np.abs(x) < 0.115) & (y > -0.02)] = C_GOLD + (1.0,)
# 绿眼（写在刘海之后；带下移到 0.845-0.885，实测落在脸上）
eye = head & (z > 0.845) & (z < 0.885) & (y > 0.055) & (np.abs(x) > 0.012) & (np.abs(x) < 0.062)
vc[eye] = C_EYE + (1.0,)
# 嘴压暗
vc[head & (z > 0.805) & (z < 0.835) & (y > 0.060) & (np.abs(x) < 0.020)] = C_MOUTH + (1.0,)

# --- 上身 ---
# 规则顺序 = 优先级：后写的覆盖先写的（领/蝴蝶结压在衬衣上）
torso = (~head) & (z > 0.60)
arm_out = np.abs(x) > 0.105                       # 袖子（外套）
vc[torso & ~arm_out] = C_TEAL + (1.0,)            # 躯干默认外套/背
vc[torso & ~arm_out & (z < 0.74) & (y > 0.035) & (np.abs(x) < 0.075)] = C_WHITE + (1.0,)  # 前胸白衬衣
vc[torso & ~arm_out & (z > 0.72) & (np.abs(x) < 0.105)] = C_TEAL + (1.0,)  # 水手领/肩压回青
vc[torso & arm_out] = C_TEAL + (1.0,)             # 袖子
vc[arm_out & (z < 0.60)] = C_WHITE + (1.0,)       # 袖口以下露的手：先算皮肤
hand = (np.abs(x) > 0.24) & (z < 0.62)
vc[hand] = C_SKIN + (1.0,)
vc[arm_out & (np.abs(x) < 0.24) & (z < 0.62) & (z > 0.50)] = C_WHITE + (1.0,)  # 白袖口
# 长发垂背/胸前：写在躯干之后才压得住外套色（垂在校服上的头发）
longhair = (~head) & (z > 0.60) & ((y < -0.045) | ((y > 0.055) & (np.abs(x) > 0.055) & (np.abs(x) < 0.115))) & (np.abs(x) < 0.135)
vc[longhair] = C_HAIR + (1.0,)
# 红蝴蝶结（领口正中）
vc[(z > 0.68) & (z < 0.78) & (y > 0.055) & (np.abs(x) < 0.045)] = C_RED + (1.0,)
# 腰以下：裙（probe_limbs：裙体 |x|≤0.15，手在 |x|≥0.259 z 0.51-0.55，
# 不加 x 上限会把 A-pose 下垂的手刷成裙青——预览实测踩到）
vc[(z <= 0.60) & (z > 0.465) & (np.abs(x) < 0.24)] = C_TEAL + (1.0,)
vc[(z <= 0.60) & (z > 0.465) & (np.abs(x) < 0.24) & (np.abs(x) > 0.16)] = C_TEAL2 + (1.0,)   # 裙摆外缘花纹感
vc[(z <= 0.465) & (z > 0.435)] = C_WHITE + (1.0,)                       # 白荷叶边
vc[(z <= 0.435) & (z > 0.36) & (np.abs(x) < 0.10)] = C_BLACK + (1.0,)   # 黑短裤

# --- 腿 ---
vc[(z <= 0.36) & (z > 0.16)] = C_SKIN + (1.0,)
vc[(z <= 0.16) & (z > 0.055)] = C_WHITE + (1.0,)                        # 白堆堆袜
vc[z <= 0.055] = C_SHOE + (1.0,)                                        # 棕鞋

# 清理旧色层
for old in list(me.color_attributes):
    me.color_attributes.remove(old)
layer = me.color_attributes.new(name="vc", type="FLOAT_COLOR", domain="POINT")
layer.data.foreach_set("color", vc.reshape(-1))
print(f"[vc] set; skin={int(((vc[:,0]>0.9)&(vc[:,1]>0.7)&(vc[:,1]<0.9)).sum())} verts total={len(vc)}")

# ---------- 材质：顶点色 → Emission ----------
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

if preview:
    # EEVEE 渲 front(+y→相机在+y) / side(+x) / back，512px，看分区对不对
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"   # 5.2 里 Eevee Next 的枚举名
    scene.eevee.taa_render_samples = 8
    cam_data = bpy.data.cameras.new("prev_cam")
    for tag, loc in [("front", (0.0, 2.2, 0.55)), ("side", (2.2, 0.0, 0.55)),
                     ("back", (0.0, -2.2, 0.55))]:
        cam = bpy.data.objects.new("prev_" + tag, cam_data)
        scene.collection.objects.link(cam)
        cam.location = loc
        # 对准身体中心：-Z 指向 target-loc，up 取世界 Z
        cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        # 只渲网格：隐藏骨架
        for o in bpy.data.objects:
            o.hide_render = (o != ob)
        scene.render.resolution_x = 512
        scene.render.resolution_y = 768
        scene.render.filepath = os.path.join(outdir, f"preview_{tag}.png")
        bpy.ops.render.render(write_still=True)
        print("[preview]", scene.render.filepath)
    sys.exit(0)

# ---------- 烘焙 ----------
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.device = "CPU"
scene.render.bake.use_selected_to_active = False

img_tint = bpy.data.images.new("matsuri_tint", RES, RES)
img_ao = bpy.data.images.new("matsuri_ao", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode          # 目标图节点：active 但不连线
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

# ---------- 合成 tint × (0.55 + 0.45·ao) ----------
buf_t = np.empty(RES * RES * 4, dtype=np.float32)
buf_a = np.empty(RES * RES * 4, dtype=np.float32)
img_tint.pixels.foreach_get(buf_t)
img_ao.pixels.foreach_get(buf_a)
tint = buf_t.reshape(-1, 4)
ao = buf_a.reshape(-1, 4)[:, :3].mean(axis=1)
tint[:, :3] *= (0.55 + 0.45 * ao)[:, None]
img_tint.name = "matsuri_basecolor"
img_tint.pixels.foreach_set(tint.reshape(-1))
img_tint.pack()
print("[compose] packed", img_tint.name)

# ---------- 挂回材质：Base Color = 合成图 ----------
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], outn.inputs["Surface"])

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("[stageE] saved ->", out_path)
