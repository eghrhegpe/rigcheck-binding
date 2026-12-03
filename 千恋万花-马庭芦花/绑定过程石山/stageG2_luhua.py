"""stageG2_luhua.py — 芦花贴图 v5：部件 mask + 混合取色（治 v4 头发串色）

v4（纯 stageG 投影）问题：没有部件语义，头发岛采到衣服立绘区→串色，下身碎岛马赛克。
v5 策略：先按 z/x/y 给每岛分部件，再按部件分两类取色：
  - 纯色部件（头发/脸/裙/腿/靴/衬衣）：直接 v3 调色板固定色 → 杜绝串色
  - 花纹部件（羽织/和领/系带/花夹）：立绘投影采样 → 保花纹（这些部件立绘上有清晰图案，
    且在模型上不与头发重叠，采样安全）
跑法（cwd = 仓库根）：
  blender -b 千恋万花-马庭芦花/绑定成品/luhua_animated.blend \
      --python 千恋万花-马庭芦花/.work/stageG2_luhua.py -- \
      --out 千恋万花-马庭芦花/绑定成品/luhua_textured_v5.blend \
      --outdir 千恋万花-马庭芦花/.work
"""
import os, sys, json
import colorsys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT_BLEND = os.path.abspath(opt("--out", "千恋万花-马庭芦花/绑定成品/luhua_textured_v5.blend"))
OUTDIR = os.path.abspath(opt("--outdir", "千恋万花-马庭芦花/.work"))
ASSET = os.path.abspath("千恋万花-马庭芦花")
ART_FRONT = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_front.png")
ART_BACK = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_back.png")
RES = 2048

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
    print("[stageG2_lh] smart_uv done")
else:
    print("[stageG2_lh] uv exists")

# ---------- 1. UV 岛 ----------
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
edge_index = {}
lvi = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", lvi)
for f in polys:
    ls, n = f.loop_start, f.loop_total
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
        if pi == pj:
            union(fi, fj)
islands = {}
for f in polys:
    islands.setdefault(find(f.index), []).append(f.index)
print(f"[stageG2_lh] faces={len(polys)} islands={len(islands)}")

vmin = P.min(axis=0); vmax = P.max(axis=0)
span = np.maximum(vmax - vmin, 1e-6)
def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# ---------- 2. 部件调色板（v3 调色板，sRGB → linear） ----------
PAL = {
    "hair":   srgb2lin([0.48, 0.24, 0.35]),   # 玫瑰紫
    "hair2":  srgb2lin([0.55, 0.28, 0.40]),   # 发梢稍亮
    "skin":   srgb2lin([0.93, 0.80, 0.72]),   # 肤
    "eye":    srgb2lin([0.20, 0.55, 0.35]),   # 绿瞳
    "mouth":  srgb2lin([0.60, 0.30, 0.30]),   # 嘴
    "shirt":  srgb2lin([0.93, 0.93, 0.90]),   # 白衬衣
    "skirt":  srgb2lin([0.20, 0.40, 0.34]),   # 裙青绿
    "boot":   srgb2lin([0.35, 0.22, 0.18]),   # 棕靴
    "haori":  srgb2lin([0.92, 0.80, 0.42]),   # 羽织黄（花纹由采样增强）
    "collar": srgb2lin([0.87, 0.55, 0.62]),   # 和领粉（条纹由采样增强）
    "ribbon": srgb2lin([0.30, 0.52, 0.45]),   # 绿系带
    "flake":  srgb2lin([0.85, 0.50, 0.60]),   # 花夹粉
}

# 采样色域门（HSV）：部件名 → (中心色相, 色相容差, 饱和度门限)
# 采样色若饱和度 < s_lo（白/灰高光）→ 放行（保留白花/白纹）；否则色相偏离中心超 tol → 串色，回退基色。
# 中心色相按 PAL 基色反算（linear→sRGB→HSV 的 h）。
def _hue_of(rgb_srgb):
    r, g, b = [max(0.0, min(1.0, float(v))) for v in rgb_srgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h  # 0~1

def _s2srgb(lin):
    v = float(lin)
    return v * 12.92 if v <= 0.0031308 else 1.055 * (v ** (1 / 2.4)) - 0.055

COLOR_GATE = {}
for _p in ("haori", "collar", "ribbon", "flake"):
    _lin = PAL[_p]
    COLOR_GATE[_p] = (_hue_of([_s2srgb(v) for v in _lin]), 0.10, 0.15)

# 跨带大岛兜底（v3 z 带）：按最小 z 判，取连贯纯色
FALL = [(0.80, srgb2lin([0.48, 0.24, 0.35])),   # >0.80 头发
        (0.55, srgb2lin([0.92, 0.80, 0.42])),   # >0.55 羽织黄
        (0.35, srgb2lin([0.20, 0.40, 0.34])),   # >0.35 裙青
        (0.25, srgb2lin([0.93, 0.80, 0.72])),   # >0.25 腿肤
        (0.0,  srgb2lin([0.35, 0.22, 0.18]))]   # 靴

# ---------- 3. 立绘 ----------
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
    img.name = f"art2_lh_{tag}"
    print(f"[stageG2_lh] art_{tag} {w}x{h}")

def sample(tag, nx, nz, rad=8):
    a = art[tag]
    x0, x1, y0, y1 = a["bbox"]
    u = x0 + nx * (x1 - x0)
    v = y1 - nz * (y1 - y0)
    w, h = a["w"], a["h"]
    for r in (rad, rad * 3):
        i0, i1 = max(0, int(v - r)), min(h, int(v + r) + 1)
        j0, j1 = max(0, int(u - r)), min(w, int(u + r) + 1)
        m = a["valid"][i0:i1, j0:j1]
        if m.sum() >= 4:
            c = a["px"][i0:i1, j0:j1, :3][m].mean(axis=0)
            return srgb2lin(c), True
    return None, False

# ---------- 4. 部件分类（脸朝 -Y，优先级从上到下） ----------
def classify(ctr, ny):
    x, y, z = ctr
    ax = abs(x)
    # 头发：z>0.80 全部 + 垂在肩前的辫子
    if z > 0.80:
        return "hair", "flat"
    if z > 0.50 and 0.045 <= ax < 0.125 and y < 0.02:
        return "hair", "flat"
    # 后发
    if 0.72 < z <= 0.85 and y > 0.02 and 0.028 < ax < 0.095:
        return "hair", "flat"
    # 花夹
    if 0.70 < z <= 0.80 and 0.060 < ax < 0.115 and y < -0.02:
        return "flake", "sample"
    # 脸
    if 0.78 < z < 0.90 and y < -0.040 and ax < 0.062:
        return "skin", "flat"
    # 刘海
    if 0.885 <= z < 0.965 and y < -0.045 and ax < 0.075:
        return "hair", "flat"
    # 眼/嘴
    if 0.825 < z < 0.862 and y < -0.058 and 0.015 < ax < 0.055:
        return "eye", "flat"
    if 0.805 < z < 0.835 and y < -0.060 and ax < 0.020:
        return "mouth", "flat"
    # 腿 / 靴
    if 0.25 < z <= 0.35:
        return "skin", "flat"
    if z <= 0.25:
        return "boot", "flat"
    # 裙
    if 0.35 < z <= 0.55 and ax < 0.15:
        return "skirt", "flat"
    # 大袖（羽织，花纹采样）
    if ax > 0.15 and 0.35 < z < 0.80:
        return "haori", "sample"
    # 上身 0.55–0.80
    if 0.55 < z <= 0.80:
        # 和领（粉，条纹采样）
        if 0.71 < z <= 0.80 and ax < 0.095 and y < -0.02:
            return "collar", "sample"
        # 系带（绿，采样）
        if 0.60 < z <= 0.72 and ax < 0.035 and y < -0.05:
            return "ribbon", "sample"
        # 衬衣（白，纯色）
        if 0.55 < z <= 0.76 and ax < 0.050 and y < -0.035:
            return "shirt", "flat"
        # 羽织前襟（黄，花纹采样）
        return "haori", "sample"
    # 兜底
    return "skirt", "flat"

# ---------- 5. 每岛取色 ----------
corner_color = np.zeros((len(me.loops), 4))
corner_color[:, 3] = 1.0
report = {"islands": len(islands), "by_part": {}, "sample_used": 0, "flat_used": 0, "sample_fallback": 0}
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

    # 跨带大岛（z 跨度 > 0.10）：质心判部件会穿帮 → 按 v3 z 带兜底（用最小 z 判，
    # 让裙摆/腿这类连贯件拿到一致色），不算入部件统计。
    vzs = P[verts, 2]
    if vzs.max() - vzs.min() > 0.10:
        lin = next(f[1] for f in FALL if vzs.min() > f[0])
        lidx = [l for fi in flist
                for l in range(polys[fi].loop_start, polys[fi].loop_start + polys[fi].loop_total)]
        corner_color[lidx, :3] = lin
        corner_color[lidx, 3] = 1.0
        report["by_part"]["crossband"] = report["by_part"].get("crossband", 0) + 1
        continue

    part, mode = classify(ctr, ny_avg)
    report["by_part"][part] = report["by_part"].get(part, 0) + 1

    if mode == "flat":
        lin = PAL[part]
        report["flat_used"] += 1
    else:
        # 花纹部件：投影采样；front/back 按脸朝 -Y
        tag = "front" if (ctr[1] < -0.03 or (abs(ctr[1]) <= 0.03 and ny_avg >= 0)) else "back"
        c, ok = sample(tag, nx_, nz_)
        if ok:
            # HSV 色域门：采样色饱和度低于 s_lo（白/灰高光）→ 放行；
            # 否则色相偏离部件中心超 tol → 判串色，回退基色。
            base = PAL[part]
            h0, tol, s_lo = COLOR_GATE[part]
            crgb = [_s2srgb(float(v)) for v in c[:3]]
            ch, cs, cv = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, v)) for v in crgb])
            dh = abs(ch - h0)
            dh = min(dh, 1.0 - dh)
            if cs < s_lo or dh <= tol:
                lin = c
                report["sample_used"] += 1
            else:
                lin = base
                report["sample_fallback"] += 1
        else:
            lin = PAL[part]
            report["sample_fallback"] += 1

    lidx = [l for fi in flist
            for l in range(polys[fi].loop_start, polys[fi].loop_start + polys[fi].loop_total)]
    corner_color[lidx, :3] = lin
    corner_color[lidx, 3] = 1.0

layer = me.color_attributes.get("isl") or me.color_attributes.new(
    name="isl", type="FLOAT_COLOR", domain="CORNER")
layer.data.foreach_set("color", corner_color.reshape(-1))
os.makedirs(OUTDIR, exist_ok=True)
with open(os.path.join(OUTDIR, "island_colors_luhua_v5.json"), "w", encoding="utf-8") as fp:
    json.dump(report, fp, ensure_ascii=False, indent=1)
print(f"[stageG2_lh] by_part={report['by_part']}")
print(f"[stageG2_lh] flat={report['flat_used']} sample={report['sample_used']} sample_fb={report['sample_fallback']}")

# ---------- 6. 烘焙 ----------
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
img_tint = bpy.data.images.new("luhua_tint_v5", RES, RES)
img_ao = bpy.data.images.new("luhua_ao_v5", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode
uvnode.select = True
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] tint v5 done")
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
img_tint.name = "luhua_basecolor_v5"
img_tint.colorspace_settings.name = "sRGB"
img_tint.pixels.foreach_set(tint.reshape(-1))
img_tint.pack()
print("[compose] packed")
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img_tint
tex.interpolation = "Linear"
nt.links.new(tex.outputs["Color"], bsdf2.inputs["Base Color"])
nt.links.new(bsdf2.outputs["BSDF"], outn.inputs["Surface"])

# ---------- 7. 预览 ----------
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("prev_lh5")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
from mathutils import Vector
for tag, loc in [("front", (0.0, -2.2, 0.55)), ("side", (2.2, 0.0, 0.55)), ("back", (0.0, 2.2, 0.55))]:
    cam = bpy.data.objects.new("prev_lh5_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"stageG2_preview_{tag}.png")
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
print("[stageG2_lh] saved ->", OUT_BLEND, OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
