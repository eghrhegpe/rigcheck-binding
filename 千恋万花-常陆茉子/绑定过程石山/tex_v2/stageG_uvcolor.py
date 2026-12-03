"""stageG_uvcolor.py — UV 岛 → 原画真色回灌（openagi《角色3D结构生成对照》口径，茉子贴图 v2）

对 stageE「手工调色板分区」的升级：不再人肉定 12 个色，而是
  1. 把网格按 UV 连通切成岛（Smart UV 的岛边界即采样单元）；
  2. 每岛取世界质心 → 归一化投影到正面/背面 T-pose 图（按岛平均法向 y 分向，
     y>0 用正面、y<0 用背面——openagi 的「front 没见过的岛不硬借正面色」同思路）；
  3. 窗口均值取色（跳过白底/透明），sRGB→linear 后写进 CORNER 域色属性；
  4. EMIT 烘 2048 × AO（复刻 stageE 合成口径 0.55+0.45·ao）。
采不到有效像素的岛回落 z 高度带兜底色（stageE 腿部规则），计数进 json。

跑法（cwd = 仓库根）：
  blender -b 千恋万花-常陆茉子/绑定成品/matsuri_rigged_v5.blend \
      --python 千恋万花-常陆茉子/.work/tex_v2/stageG_uvcolor.py -- \
      --out 千恋万花-常陆茉子/.work/tex_v2/matsuri_tex_v2.blend \
      --outdir 千恋万花-常陆茉子/.work/tex_v2
"""
import os
import sys
import json
import math
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT_BLEND = os.path.abspath(opt("--out", ".work/tex_v2/matsuri_tex_v2.blend"))
OUTDIR = os.path.abspath(opt("--outdir", ".work/tex_v2"))
ASSET = os.path.abspath("千恋万花-常陆茉子")
ART_FRONT = os.path.join(ASSET, "校服-三视图/常陆茉子-校服-Tpose-正面.png")
ART_BACK = os.path.join(ASSET, "校服-三视图/常陆茉子-校服-Tpose-背面.png")
RES = 2048

ob = bpy.data.objects["Matsuri_Body"]
me = ob.data

# ---------- 1. UV 岛：共享边且两端 UV 一致 → 同岛 ----------
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
uvl = me.uv_layers.active
uvs = np.empty(len(me.loops) * 2)
uvl.data.foreach_get("uv", uvs)
uvs = uvs.reshape(-1, 2)

polys = me.polygons
EDGE_EPS = 1e-5
def uvkey(uv):
    return (round(uv[0] / EDGE_EPS), round(uv[1] / EDGE_EPS))

# face -> 其每条边的 (uvkey_min, uvkey_max)（两个 loop 的 uv 组成）
face_edge_uv = {}
edge_index = {}   # edge_key -> list of (face, pair)
lvi = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", lvi)
for f in polys:
    ls, n = f.loop_start, f.loop_total
    # 用 loops 的 uv：第 i 个 loop 对应边 (v_i, v_{i+1})
    for i in range(n):
        vi = int(lvi[ls + i]); vj = int(lvi[ls + (i + 1) % n])
        ua = uvs[ls + i]; ub = uvs[ls + (i + 1) % n]
        k = tuple(sorted((vi, vj)))
        pair = tuple(sorted((uvkey(ua), uvkey(ub))))
        edge_index.setdefault(k, []).append((f.index, pair))

parent = list(range(len(polys)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
for k, lst in edge_index.items():
    for i in range(len(lst) - 1):
        fi, pi = lst[i]; fj, pj = lst[i + 1]
        if pi == pj:                      # 同一条边、两端 UV 相同 → UV 连通
            union(fi, fj)
islands = {}
for f in polys:
    islands.setdefault(find(f.index), []).append(f.index)
print(f"[stageG] faces={len(polys)} islands={len(islands)}")

# ---------- 2. 每岛：世界质心 / 平均法向 y / loop 列表 ----------
vmin = P.min(axis=0); vmax = P.max(axis=0)
span = np.maximum(vmax - vmin, 1e-6)
def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# 兜底色（stageE 腿部/全身规则的线性值）
FALL = [(0.78, srgb2lin([0.085, 0.055, 0.038])),      # >0.78 头发
        (0.60, srgb2lin([0.075, 0.135, 0.145])),      # >0.60 校服青
        (0.465, srgb2lin([0.075, 0.135, 0.145])),
        (0.435, srgb2lin([0.90, 0.90, 0.88])),        # 荷叶边
        (0.36, srgb2lin([0.045, 0.045, 0.05])),       # 短裤
        (0.16, srgb2lin([0.80, 0.55, 0.44])),         # 腿肤
        (0.055, srgb2lin([0.90, 0.90, 0.88])),        # 袜
        (0.0, srgb2lin([0.22, 0.13, 0.08]))]          # 鞋

art = {}
for tag, path in (("front", ART_FRONT), ("back", ART_BACK)):
    img = bpy.data.images.load(path)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    px = buf.reshape(h, w, 4)[::-1]        # blender 底行在前 → 转成图顶在前，采样统一图坐标
    if img.channels == 4 and float(px[..., 3].min()) < 0.5:
        valid = px[..., 3] > 0.5
    else:
        bg = np.median(px[:, :12, :3], axis=1)         # 米色渐变底：逐行取左缘中值
        diff = np.abs(px[..., :3] - bg[:, None, :]).sum(axis=2)
        valid = diff > 0.15
    ys, xs = np.where(valid)
    # percentile bbox：抗噪点，别让 1 个噪像素把对齐框撑到全图
    xa, xb = np.percentile(xs, [2, 98]); ya, yb = np.percentile(ys, [1, 99])
    bbox = (float(xa), float(xb), float(ya), float(yb))
    art[tag] = {"px": px, "w": w, "h": h, "bbox": bbox, "valid": valid}
    img.name = f"art_{tag}"
    print(f"[stageG] art_{tag} {w}x{h} bbox={tuple(round(v,1) for v in bbox)} validpx={int(valid.sum())}")

def sample(tag, nx, nz, rad=8):
    a = art[tag]
    x0, x1, y0, y1 = a["bbox"]
    u = x0 + nx * (x1 - x0)
    # px 已翻成图顶在前（行 0 = 图顶），nz=1（模型顶）→ y0（bbox 顶）
    v = y1 - nz * (y1 - y0)
    w, h = a["w"], a["h"]
    for r in (rad, rad * 3):
        i0, i1 = max(0, int(v - r)), min(h, int(v + r) + 1)
        j0, j1 = max(0, int(u - r)), min(w, int(u + r) + 1)
        m = a["valid"][i0:i1, j0:j1]
        if m.sum() >= 4:
            c = a["px"][i0:i1, j0:j1, :3][m].mean(axis=0)
            return c, True
    return None, False

n_islands = len(islands)
corner_color = np.zeros((len(me.loops), 4))
corner_color[:, 3] = 1.0
report = {"islands": n_islands, "sampled": 0, "fallback": 0,
          "front_used": 0, "back_used": 0, "colors": []}
for root, flist in islands.items():
    lverts = set()
    ny_sum = 0.0; area_sum = 0.0
    for fi in flist:
        f = polys[fi]
        ls, n = f.loop_start, f.loop_total
        lverts.update(int(v) for v in lvi[ls:ls + n])
        ny_sum += f.normal.y * f.area; area_sum += f.area
    verts = np.array(sorted(lverts))
    ctr = P[verts].mean(axis=0)
    nx_ = (ctr[0] - vmin[0]) / span[0]
    nz_ = (ctr[2] - vmin[2]) / span[2]
    ny_avg = ny_sum / max(area_sum, 1e-9)
    # 分向以位置为主、法向为辅：垂在身后的卷发束法向朝前（ny 0.5~0.7 实测），
    # 按法向判会采到正面白衬衣；y<-0.03 在躯干平面之后必是背面件，反之亦然
    if ctr[2] < 0.60 and abs(ctr[0]) < 0.12 and ctr[1] > -0.06:
        tag = "front"       # 大腿/短裤：背面图中央被裙摆遮挡（实测采到裙青）。裙背后表面 y≈-0.10 以下不受影响
    elif ctr[2] < 0.40:
        tag = "front"       # 外侧腿/鞋同理
    elif ctr[1] < -0.03:
        tag = "back"
    elif ctr[1] > 0.03:
        tag = "front"
    else:
        tag = "front" if ny_avg >= 0 else "back"
    c, ok = sample(tag, nx_, nz_)
    if ok:
        report["sampled"] += 1
        report["front_used" if tag == "front" else "back_used"] += 1
        lin = srgb2lin(c)
    else:
        report["fallback"] += 1
        lin = next(f[1] for f in FALL if ctr[2] > f[0])
    lidx = [l for fi in flist
            for l in range(polys[fi].loop_start, polys[fi].loop_start + polys[fi].loop_total)]
    corner_color[lidx, :3] = lin
    corner_color[lidx, 3] = 1.0
    report["colors"].append({"island": root, "nfaces": len(flist),
                             "center": [round(float(v), 4) for v in ctr],
                             "ny": round(float(ny_avg), 3), "view": tag if ok else "fallback",
                             "rgb_lin": [round(float(v), 4) for v in lin]})

layer = me.color_attributes.get("isl") or me.color_attributes.new(
    name="isl", type="FLOAT_COLOR", domain="CORNER")
layer.data.foreach_set("color", corner_color.reshape(-1))
with open(os.path.join(OUTDIR, "island_colors.json"), "w", encoding="utf-8") as fp:
    json.dump(report, fp, ensure_ascii=False, indent=1)
print(f"[stageG] sampled={report['sampled']} front={report['front_used']} "
      f"back={report['back_used']} fallback={report['fallback']}")

# ---------- 3. 材质：CORNER 色 → Emission（复刻 stageE 烘焙口径） ----------
mat = me.materials[0]
nt = mat.node_tree
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
vcol = nt.nodes.new("ShaderNodeVertexColor")
vcol.layer_name = "isl"
nt.links.new(vcol.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.0
nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.device = "CPU"
scene.render.bake.use_selected_to_active = False

img_tint = bpy.data.images.new("matsuri_tint_v2", RES, RES)
img_ao = bpy.data.images.new("matsuri_ao_v2", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode
uvnode.select = True
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob

scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] tint v2 done")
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
img_tint.name = "matsuri_basecolor_v2"
img_tint.colorspace_settings.name = "sRGB"
img_tint.pixels.foreach_set(tint.reshape(-1))
img_tint.pack()

nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
tex.interpolation = "Linear"
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], outn.inputs["Surface"])

# ---------- 4. 预览渲图（与 stageE 相机一致） ----------
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("prev_cam")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
for tag, loc in [("front", (0.0, 2.2, 0.55)), ("side", (2.2, 0.0, 0.55)),
                 ("back", (0.0, -2.2, 0.55))]:
    cam = bpy.data.objects.new("prev_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    from mathutils import Vector
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"preview_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[preview]", scene.render.filepath)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("[stageG] saved ->", OUT_BLEND)
