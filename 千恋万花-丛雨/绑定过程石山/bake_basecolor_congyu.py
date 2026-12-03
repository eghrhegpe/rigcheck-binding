"""丛雨 v3 底色烘焙：分区顶点色 → Emit 烘 + AO 烘 → tint×(0.55+0.45·ao) 合成（2026-11-28）
抄 朝武芳乃 bake_basecolor_v2.py 的烘法（Emit+AO, 2048px, margin 8），分区规则按
measure_zones.py 在 **v3 规范系**（脸 -Y、臂 ±X 水平 z≈0.73）上的实测带写：
  默认白上衣；腰带黄 0.40-0.565；裙摆粉缘 0.32-0.36；
  腿：袜白 0.055-0.28 / 绝对领域肤 0.28-0.32 / 鞋红 z<0.055（脚尖朝 -Y）；
  长发垂两侧+背后 |x|>0.115 z 0.32-0.62（画在裙/腰之上、袖之下）；
  袖粉 |x|>0.09 z 0.575-0.795，手肤 |x|>0.265 z>0.68；
  领粉（胸前正中窄带 y<-0.125）；头 z>0.76 默认发绿，脸肤 y<-0.05 |x|<0.115 z 0.78-0.905，
  眼红 z 0.84-0.895 |x| 0.015-0.065 y<-0.10，头顶紫蝴蝶结 z>0.955。
输入 .work/congyu_tex_uv.blend（已 Smart UV），输出 .work/congyu_tex.blend（贴图已 pack）。
用法: blender -b <uv.blend> --python bake_basecolor_congyu.py -- --out <tex.blend>
"""
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = argv[argv.index("--out") + 1] if "--out" in argv else None
RES = 2048

ob = bpy.data.objects["congyu_body"]
me = ob.data
bpy.context.view_layer.objects.active = ob
assert me.uv_layers, "run uv_unwrap_congyu.py first"

co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
x, y, z = P[:, 0], P[:, 1], P[:, 2]
ax = np.abs(x)

# ---- 立绘配色（三视图_front.png 目测）----
C_HAIR  = (0.75, 0.87, 0.72)   # 淡绿长发
C_HAIRS = (0.62, 0.76, 0.60)   # 发暗部
C_SKIN  = (0.96, 0.86, 0.78)   # 脸/手/大腿
C_WHITE = (0.94, 0.93, 0.91)   # 上衣/裙/袜
C_PINK  = (0.93, 0.62, 0.70)   # 大袖/裙缘
C_COL   = (0.85, 0.30, 0.40)   # 领粉缘/鞋红共用深粉
C_OBI   = (0.92, 0.78, 0.40)   # 黄腰带+蝴蝶结
C_RIB   = (0.48, 0.38, 0.62)   # 紫头饰
C_EYE   = (0.75, 0.25, 0.40)   # 红瞳

vc = np.zeros((len(P), 4))
vc[:] = C_WHITE + (1.0,)                        # 默认：白上衣
# --- 腰/裙 ---
obi = (z > 0.40) & (z < 0.565)
vc[obi] = C_OBI + (1.0,)
hem = (z > 0.32) & (z < 0.36) & (ax < 0.30)     # 裙摆粉缘
vc[hem] = C_PINK + (1.0,)
# --- 腿：袜/绝对领域/鞋 ---
leg = ax < 0.12
vc[leg & (z > 0.055) & (z < 0.28)] = C_WHITE + (1.0,)   # 白过膝袜
vc[leg & (z >= 0.28) & (z < 0.32)] = C_SKIN + (1.0,)    # 露肤
vc[z < 0.055] = C_COL + (1.0,)                          # 红鞋
# --- 长发垂躯干两侧+背后（画在裙/腰之上）---
veil = (ax > 0.115) & (z > 0.32) & (z < 0.62)
vc[veil] = C_HAIR + (1.0,)
vc[veil & (y > 0.08)] = C_HAIRS + (1.0,)                # 背后发暗部
# --- 袖与手（覆盖垂发的上段）---
sleeve = (ax > 0.09) & (z > 0.575) & (z < 0.795)
vc[sleeve] = C_PINK + (1.0,)
vc[sleeve & (ax > 0.265) & (z > 0.68)] = C_SKIN + (1.0,)   # 袖外手
# --- 胸前黄蝴蝶结（腰封正前方凸块；measure obi-front y<-0.08 带在 z 0.40-0.56 n=424。
#     上一版 z 0.50-0.68 把胸部凸前误画成大黄块——胸凸 y 也到 -0.16，必须限 z<0.58）---
bow = (y < -0.115) & (z > 0.38) & (z < 0.58) & (ax < 0.16)
vc[bow] = C_OBI + (1.0,)
# --- 领（胸前正中窄带）---
vc[(z > 0.66) & (z < 0.75) & (y < -0.125) & (ax < 0.075)] = C_COL + (1.0,)
# --- 头：按**连通块**分脸/眼/发（实测 39 岛：脸=独立岛 1992 顶点 y-0.135..-0.043，
#     眼=4 个小岛 41~142 顶点，发+刘海=大壳 6557 顶点；几何 y 盒子会把刘海壳误判成脸，
#     2026-11-28 v2 渲图脸上粉斑过大即此因）---
import bmesh
from collections import deque
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table()
vl = bm.verts.layers.int.new("comp")
for v in bm.verts: v[vl] = -1
cid = 0
for v in bm.verts:
    if v[vl] >= 0: continue
    q = deque([v]); v[vl] = cid
    while q:
        u = q.popleft()
        for e in u.link_edges:
            w = e.other_vert(u)
            if w[vl] < 0: w[vl] = cid; q.append(w)
    cid += 1
comp = np.array([v[vl] for v in bm.verts])
bm.free()

head = z > 0.76
vc[head] = C_HAIR + (1.0,)                        # 发（含刘海大壳）
# 脸岛：质心 y 最靠前、规模 500~5000、z 跨 0.75~0.98
face_ids = []
for c in range(cid):
    m = comp == c
    n = int(m.sum())
    if not (500 < n < 5000) or z[m].max() < 0.90 or z[m].min() > 0.80:
        continue
    if y[m].mean() < -0.075 and x[m].mean() > -0.015:   # 脸岛质心偏前、略偏 -x（实测 x -0.085..0.065）
        face_ids.append(c)
face = np.isin(comp, face_ids) & head
vc[face] = C_SKIN + (1.0,)
# 眼岛：脸区前方的小岛（n<300、y<-0.085、0.82<z<0.90）
eye_ids = [c for c in range(cid) if (comp == c).sum() < 300
           and y[comp == c].mean() < -0.085 and 0.82 < z[comp == c].mean() < 0.90]
eye = np.isin(comp, eye_ids)
vc[eye] = C_EYE + (1.0,)
vc[(z > 0.955) & (ax < 0.14)] = C_RIB + (1.0,)          # 头顶紫蝴蝶结
print("face islands:", face_ids, "eye islands:", eye_ids)

layer = me.color_attributes.new(name="vc", type="FLOAT_COLOR", domain="POINT")
layer.data.foreach_set("color", vc.reshape(-1))
print("vertex colors set:", ", ".join(f"{n}={int(m.sum())}" for n, m in
      [("obi", obi), ("veil", veil), ("sleeve", sleeve), ("face", face), ("eye", eye)]))

# ---- 材质：顶点色→Emission，烘 EMIT 再烘 AO ----
mat = me.materials[0] if me.materials else bpy.data.materials.new("congyu_base")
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

img_tint = bpy.data.images.new("congyu_tint", RES, RES)
img_ao = bpy.data.images.new("congyu_ao", RES, RES)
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

# ---- 接成常规 Base Color 材质 ----
nt.links.remove(out.inputs["Surface"].links[0])
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], out.inputs["Surface"])
# Workbench 的 TEXTURE 着色读的是 **active 图像节点**；烘完时 active 还停在未打包的 AO 图上
# → 视口/Workbench 渲出纯黑（2026-11-28 实测）。必须把 active 指回最终贴图的节点。
nt.nodes.active = tex
img_ao.pack()   # AO 中间件也打包，免得残留未打包引用

if out_path:
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("saved →", out_path)
