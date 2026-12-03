"""stageG_luhua.py — UV 岛 → 立绘真色回灌（茉子 stageG 平移，芦花 v4 贴图）

与 tex_luhua.py 的 z 带分区纯色升级：不再手写几十条坐标规则，而是
  1. UV 岛 = 采样单元（Smart UV 已从 tex_luhua.py 出）；
  2. 每岛世界质心 → 归一化投影到正面/背面 T-pose 立绘（脸朝 -Y：y<-0.03 front / y>0.03 back）；
  3. 窗口均值取色（跳白底/透明），sRGB→linear 写 CORNER 域色属性；
  4. EMIT 烘 2048 × AO（0.55+0.45·ao，104 号口径）。

核心收益：羽织白花点/和领粉条纹/裙荷叶边明暗从立绘**真采**，不再降级纯色块。
跑法（cwd = 仓库根）：
  blender -b 千恋万花-马庭芦花/绑定成品/luhua_animated.blend \
      --python 千恋万花-马庭芦花/.work/stageG_luhua.py -- \
      --out 千恋万花-马庭芦花/绑定成品/luhua_textured_v4.blend \
      --outdir 千恋万花-马庭芦花/.work
"""
import os, sys, json
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT_BLEND = os.path.abspath(opt("--out", "千恋万花-马庭芦花/绑定成品/luhua_textured_v4.blend"))
OUTDIR = os.path.abspath(opt("--outdir", "千恋万花-马庭芦花/.work"))
ASSET = os.path.abspath("千恋万花-马庭芦花")
ART_FRONT = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_front.png")
ART_BACK = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_back.png")
RES = 2048

ob = bpy.data.objects["马庭芦花-v4"]
me = ob.data

# ---------- 0. UV：无则先 Smart UV（luhua_animated.blend 是动画版无 UV） ----------
if not me.uv_layers:
    me.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("[stageG_lh] smart_uv done (was missing)")
else:
    print("[stageG_lh] uv exists, keep")

# ---------- 1. UV 岛：共享边 + 两端 UV 一致 → 同岛 ----------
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
print(f"[stageG_lh] faces={len(polys)} islands={len(islands)}")

# ---------- 2. 立绘加载 ----------
vmin = P.min(axis=0); vmax = P.max(axis=0)
span = np.maximum(vmax - vmin, 1e-6)
def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# 芦花兜底色（tex_luhua.py 调色板的线性值）
FALL = [(0.80, srgb2lin([0.48, 0.24, 0.35])),       # >0.80 头发
        (0.72, srgb2lin([0.48, 0.24, 0.35])),       # >0.72 发梢
        (0.55, srgb2lin([0.92, 0.80, 0.42])),       # >0.55 上身（羽织黄）
        (0.35, srgb2lin([0.20, 0.40, 0.34])),       # >0.35 长裙青
        (0.25, srgb2lin([0.93, 0.80, 0.72])),       # >0.25 腿肤
        (0.0,  srgb2lin([0.35, 0.22, 0.18]))]       # 靴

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
    bbox = (float(xa), float(xb), float(ya), float(yb))
    art[tag] = {"px": px, "w": w, "h": h, "bbox": bbox, "valid": valid}
    img.name = f"art_lh_{tag}"
    print(f"[stageG_lh] art_{tag} {w}x{h} bbox={tuple(round(v,1) for v in bbox)} validpx={int(valid.sum())}")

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
            return c, True
    return None, False

# ---------- 3. 每岛采样（脸朝 -Y：front = -Y 侧） ----------
corner_color = np.zeros((len(me.loops), 4))
corner_color[:, 3] = 1.0
report = {"islands": len(islands), "sampled": 0, "fallback": 0,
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

    # 脸朝 -Y：y<-0.03 在角色前方 = front，y>0.03 = back
    # 大袖 |x|>0.15 是侧伸件，靠 ny 辅助判（袖面前后都有）
    if ctr[1] < -0.03:
        tag = "front"
    elif ctr[1] > 0.03:
        tag = "back"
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
os.makedirs(OUTDIR, exist_ok=True)
with open(os.path.join(OUTDIR, "island_colors_luhua.json"), "w", encoding="utf-8") as fp:
    json.dump(report, fp, ensure_ascii=False, indent=1)
print(f"[stageG_lh] sampled={report['sampled']} front={report['front_used']} "
      f"back={report['back_used']} fallback={report['fallback']}")

# ---------- 4. 材质：CORNER 色 → Emission → 烘焙 ----------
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

img_tint = bpy.data.images.new("luhua_tint_v4", RES, RES)
img_ao = bpy.data.images.new("luhua_ao_v4", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode
uvnode.select = True
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob

scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] tint v4 done")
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
img_tint.name = "luhua_basecolor_v4"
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

# ---------- 5. 预览（脸朝 -Y：front 相机在 -Y 侧） ----------
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
cam_data = bpy.data.cameras.new("prev_lh")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
from mathutils import Vector
for tag, loc in [("front", (0.0, -2.2, 0.55)), ("side", (2.2, 0.0, 0.55)),
                 ("back", (0.0, 2.2, 0.55))]:
    cam = bpy.data.objects.new("prev_lh_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"stageG_preview_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[preview]", scene.render.filepath)
for o in bpy.data.objects:
    o.hide_render = False

# ---------- 6. 导出 GLB（带动画） ----------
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
print("[stageG_lh] saved ->", OUT_BLEND, OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
