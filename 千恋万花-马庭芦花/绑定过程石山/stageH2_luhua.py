"""stageH2_luhua.py — 芦花贴图 v7：顶点级部件分类 + 投影（治 v6 大袖紫斑/腿白袜）

v6 纯投影问题：立绘有遮挡（裙摆盖腿、辫子垂到大袖），顶点落遮挡区采错色。
v7：每顶点先按 z/x/y 分部件——纯色件（发/肤/裙/靴/袖/衬衣）直接 PAL，杜绝遮挡误采；
花纹件（羽织前襟/和领/系带/花夹）才投影采样 + HSV 色域门兜底。
关键 vs v5（岛级部件）：v7 是**顶点级**分类——碎岛不参与（继承 v6 连续投影），
且大袖锁纯色（v6 教训：辫子垂到袖上会串色）。

跑法（cwd = 仓库根）：
  blender -b 千恋万花-马庭芦花/绑定成品/luhua_textured_v3.blend \
      --python 千恋万花-马庭芦花/.work/stageH2_luhua.py -- \
      --out 千恋万花-马庭芦花/绑定成品/luhua_textured_v7.blend \
      --outdir 千恋万花-马庭芦花/.work
"""
import os, sys, json, colorsys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT_BLEND = os.path.abspath(opt("--out", "千恋万花-马庭芦花/绑定成品/luhua_textured_v7.blend"))
OUTDIR = os.path.abspath(opt("--outdir", "千恋万花-马庭芦花/.work"))
ASSET = os.path.abspath("千恋万花-马庭芦花")
ART_FRONT = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_front.png")
ART_BACK = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_back.png")
RES = int(opt("--res", 2048))

ob = bpy.data.objects["马庭芦花-v4"]
me = ob.data

# ---------- 0. UV ----------
if not me.uv_layers:
    me.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("[stageH2_lh] smart_uv done")
else:
    print(f"[stageH2_lh] uv exists ({len(me.uv_layers)} layer)")

# ---------- 1. 顶点数据 ----------
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
nrm = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("normal", nrm)
N = nrm.reshape(-1, 3)
vmin = P.min(axis=0); vmax = P.max(axis=0)
span = np.maximum(vmax - vmin, 1e-6)
print(f"[stageH2_lh] verts={len(me.vertices)} vmin={np.round(vmin,3)} vmax={np.round(vmax,3)}")

def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def _s2srgb(lin):
    v = float(lin)
    return v * 12.92 if v <= 0.0031308 else 1.055 * (v ** (1 / 2.4)) - 0.055
def _hue_of(rgb_srgb):
    r, g, b = [max(0.0, min(1.0, float(v))) for v in rgb_srgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h

# ---------- 2. 部件调色板 ----------
PAL = {
    "hair":   srgb2lin([0.48, 0.24, 0.35]),
    "hair2":  srgb2lin([0.55, 0.28, 0.40]),
    "skin":   srgb2lin([0.93, 0.80, 0.72]),
    "eye":    srgb2lin([0.20, 0.55, 0.35]),
    "mouth":  srgb2lin([0.60, 0.30, 0.30]),
    "shirt":  srgb2lin([0.93, 0.93, 0.90]),
    "skirt":  srgb2lin([0.20, 0.40, 0.34]),
    "boot":   srgb2lin([0.35, 0.22, 0.18]),
    "haori":  srgb2lin([0.92, 0.80, 0.42]),
    "collar": srgb2lin([0.87, 0.55, 0.62]),
    "ribbon": srgb2lin([0.30, 0.52, 0.45]),
    "flake":  srgb2lin([0.85, 0.50, 0.60]),
}
COLOR_GATE = {}
for _p in ("haori", "collar", "ribbon", "flake"):
    _lin = PAL[_p]
    COLOR_GATE[_p] = (_hue_of([_s2srgb(v) for v in _lin]), 0.10, 0.15)

def classify_v(x, y, z):
    """逐顶点部件分类（脸朝 -Y）。返回 (part, mode)；mode=flat 固定色 / sample 投影采样。
    顺序铁律：精确区域（脸/眼/嘴/刘海/花夹）先判，大范围兜底（z>0.78 头发）最后——
    否则 z>0.78 会吞掉 z 0.78–0.90 的整张脸（v7 初版紫脸 bug）。"""
    ax = abs(x)
    # —— 精确区先判 ——
    # 脸（z 0.78–0.90 前方）
    if 0.78 < z < 0.90 and y < -0.040 and ax < 0.062: return "skin", "flat"
    # 刘海（盖在额前，z 更高）
    if 0.885 <= z < 0.965 and y < -0.045 and ax < 0.075: return "hair", "flat"
    # 眼/嘴
    if 0.825 < z < 0.862 and y < -0.058 and 0.015 < ax < 0.055: return "eye", "flat"
    if 0.805 < z < 0.835 and y < -0.060 and ax < 0.020: return "mouth", "flat"
    # 花夹
    if 0.70 < z <= 0.80 and 0.060 < ax < 0.115 and y < -0.02: return "flake", "sample"
    # 垂肩辫子 + 后发（中 z 段）
    if z > 0.50 and 0.045 <= ax < 0.125 and y < 0.02: return "hair", "flat"
    if 0.72 < z <= 0.85 and y > 0.02 and 0.028 < ax < 0.095: return "hair", "flat"
    # —— 大范围兜底最后 ——
    # 头发（z>0.78 整头，但脸/刘海已在上面对齐取走）
    if z > 0.78: return "hair", "flat"
    # 腿 / 靴（芦花裙长，0.25–0.40 整段是裙摆层叠；腿只在 z>0.40 极窄靠前露一点）
    if 0.25 < z <= 0.40:
        return "skirt", "flat"           # 裙摆层叠（实测 ax p50 0.06–0.12 全是裙）
    if z <= 0.25: return "boot", "flat"
    # 裙（含裙摆两侧，避免落到裙下白袜）
    if 0.40 < z <= 0.55 and ax < 0.15:
        if ax < 0.05 and y < -0.04 and 0.45 < z <= 0.52:
            return "skin", "flat"        # 裙摆上缘正中露的一截腿
        return "skirt", "flat"
    # 大袖（羽织外沿，纯色锁死——v6 教训：辫子垂到袖上会串色）
    if ax > 0.15 and 0.35 < z < 0.80: return "haori", "flat"
    # 上身 0.55–0.80
    if 0.55 < z <= 0.80:
        if 0.71 < z <= 0.80 and ax < 0.095 and y < -0.02: return "collar", "sample"
        if 0.60 < z <= 0.72 and ax < 0.035 and y < -0.05: return "ribbon", "sample"
        if 0.55 < z <= 0.76 and ax < 0.050 and y < -0.035: return "shirt", "flat"
        return "haori", "sample"  # 羽织前襟采样保花纹
    return "skirt", "flat"

# ---------- 3. 立绘加载 ----------
art = {}
for tag, path in (("front", ART_FRONT), ("back", ART_BACK)):
    img = bpy.data.images.load(path)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    px = buf.reshape(h, w, 4)[::-1]
    if img.channels == 4 and float(px[..., 3].min()) < 0.5:
        valid = px[..., 3] > 0.5
    else:
        bg = np.median(px[:, :12, :3], axis=1)
        diff = np.abs(px[..., :3] - bg[:, None, :]).sum(axis=2)
        valid = diff > 0.15
    ys, xs = np.where(valid)
    xa, xb = np.percentile(xs, [2, 98]); ya, yb = np.percentile(ys, [1, 99])
    art[tag] = {"px": px, "w": w, "h": h, "bbox": (float(xa), float(xb), float(ya), float(yb)), "valid": valid}
    img.name = f"artH2_lh_{tag}"
    print(f"[stageH2_lh] art_{tag} {w}x{h} bbox={tuple(round(v,1) for v in (xa,xb,ya,yb))}")

def sample_view(tag, nx, nz, rad=8):
    a = art[tag]
    x0, x1, y0, y1 = a["bbox"]
    u = x0 + nx * (x1 - x0)
    v = y1 - nz * (y1 - y0)
    w, h = a["w"], a["h"]
    i0, i1 = max(0, int(v - rad)), min(h, int(v + rad) + 1)
    j0, j1 = max(0, int(u - rad)), min(w, int(u + rad) + 1)
    m = a["valid"][i0:i1, j0:j1]
    if m.sum() >= 4:
        return a["px"][i0:i1, j0:j1, :3][m].mean(axis=0), True
    return None, False

# ---------- 4. 逐顶点：分类 → flat / sample ----------
nx_front = (P[:, 0] - vmin[0]) / span[0]
nx_back = (vmax[0] - P[:, 0]) / span[0]
nz = (P[:, 2] - vmin[2]) / span[2]
w_front = N[:, 1] * 0.5 + 0.5

vert_color = np.zeros((len(P), 3))
by_part = {}
n_flat = n_sample = n_fb = 0
for i in range(len(P)):
    x, y, z = P[i]
    part, mode = classify_v(x, y, z)
    by_part[part] = by_part.get(part, 0) + 1
    base = PAL[part]
    if mode == "flat":
        lin = PAL["hair2"] if (part == "hair" and z < 0.60) else base
        n_flat += 1
    else:
        tag = "front" if (y < -0.03 or (abs(y) <= 0.03 and w_front[i] >= 0.5)) else "back"
        c, ok = sample_view(tag, nx_front[i] if tag == "front" else nx_back[i], nz[i])
        if ok:
            h0, tol, s_lo = COLOR_GATE[part]
            crgb = [_s2srgb(float(v)) for v in c[:3]]
            ch, cs, cv = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, v)) for v in crgb])
            dh = abs(ch - h0); dh = min(dh, 1.0 - dh)
            if cs < s_lo or dh <= tol:
                lin = srgb2lin(c); n_sample += 1
            else:
                lin = base; n_fb += 1
        else:
            lin = base; n_fb += 1
    vert_color[i] = lin
print(f"[stageH2_lh] by_part={by_part}")
print(f"[stageH2_lh] flat={n_flat} sample={n_sample} fb={n_fb}")

# ---------- 5. CORNER 域顶点色 ----------
layer = me.color_attributes.get("isl") or me.color_attributes.new(
    name="isl", type="FLOAT_COLOR", domain="CORNER")
corner_color = np.zeros((len(me.loops), 4))
corner_color[:, 3] = 1.0
lvi_tmp = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", lvi_tmp)
corner_color[:, :3] = vert_color[lvi_tmp]
layer.data.foreach_set("color", corner_color.reshape(-1))

# ---------- 6. EMIT + AO 烘焙 ----------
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

img_bake_t = bpy.data.images.new("luhua_bake_v7", RES, RES)
img_ao = bpy.data.images.new("luhua_ao_v7", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_bake_t
nt.nodes.active = uvnode
uvnode.select = True
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] EMIT done")
uvnode.image = img_ao
scene.cycles.bake_type = "AO"
bpy.ops.object.bake(type="AO", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] AO done")

buf_t = np.empty(RES * RES * 4, dtype=np.float32)
buf_a = np.empty(RES * RES * 4, dtype=np.float32)
img_bake_t.pixels.foreach_get(buf_t)
img_ao.pixels.foreach_get(buf_a)
tint = buf_t.reshape(-1, 4)
ao = buf_a.reshape(-1, 4)[:, :3].mean(axis=1)
tint[:, :3] *= (0.55 + 0.45 * ao)[:, None]
img_bake_t.name = "luhua_basecolor_v7"
img_bake_t.colorspace_settings.name = "sRGB"
img_bake_t.pixels.foreach_set(tint.reshape(-1))
img_bake_t.pack()
print("[compose] packed")

nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex2 = nt.nodes.new("ShaderNodeTexImage")
tex2.image = img_bake_t
tex2.interpolation = "Linear"
nt.links.new(tex2.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], outn.inputs["Surface"])

# ---------- 7. emission 三视图预览 ----------
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("prevH2_lh")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
from mathutils import Vector
for tag, loc in [("front", (0.0, -2.2, 0.55)), ("side", (2.2, 0.0, 0.55)), ("back", (0.0, 2.2, 0.55))]:
    cam = bpy.data.objects.new("prevH2_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"v7_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[preview]", scene.render.filepath)
for o in bpy.data.objects:
    o.hide_render = False

# ---------- 8. 导出 GLB ----------
OUT_GLB = OUT_BLEND.replace(".blend", ".glb")
sc = bpy.context.scene
sc.render.fps = 30
sc.frame_start = 1
sc.frame_end = 61
arm = bpy.data.objects["RIG-Luhua_Rig_V1"]
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=True, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
print("[stageH2_lh] saved ->", OUT_BLEND, OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
