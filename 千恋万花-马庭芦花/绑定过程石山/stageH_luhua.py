"""stageH_luhua.py — 芦花贴图 v6：相机投影烘贴（绕开 UV 岛密度）

前三版全部走「UV 岛 = 采样单元」，败于 Smart UV 出的 3493 碎岛（docs/602）。
本版换根：不再看 UV 岛，**逐顶点世界位置直接投影到立绘取色**，paint 进 UV 图，再 EMIT 烘。
  - front 视图（相机 -Y 看 +Y）：u = (x-minx)/spanx，v = (z-minz)/spanz
  - back  视图（相机 +Y 看 -Y）：u = (maxx-x)/spanx（镜像），v 同
  - 混合权重 w = ny*0.5+0.5（顶点法向 y），front*0.5 + back*(1-w)：侧件两面平均
  - hair 区（z>0.78 或后发/辫子）锁定 PAL 纯色，杜绝头发采到衣服立绘 → 串色
碎岛不参与取色 → 裙摆/后背/袖口碎斑病根绕开。

跑法（cwd = 仓库根）：
  blender -b 千恋万花-马庭芦花/绑定成品/luhua_textured_v3.blend \
      --python 千恋万花-马庭芦花/.work/stageH_luhua.py -- \
      --out 千恋万花-马庭芦花/绑定成品/luhua_textured_v6.blend \
      --outdir 千恋万花-马庭芦花/.work
"""
import os, sys, json, colorsys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OUT_BLEND = os.path.abspath(opt("--out", "千恋万花-马庭芦花/绑定成品/luhua_textured_v6.blend"))
OUTDIR = os.path.abspath(opt("--outdir", "千恋万花-马庭芦花/.work"))
ASSET = os.path.abspath("千恋万花-马庭芦花")
ART_FRONT = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_front.png")
ART_BACK = os.path.join(ASSET, "和服-三视图/马庭芦花_T姿势_back.png")
RES = int(opt("--res", 2048))
FIX_HAIR = "--no-hair-fix" not in argv

ob = bpy.data.objects["马庭芦花-v4"]
me = ob.data

# ---------- 0. UV：无则先 Smart UV（v3/v6 已有，luhua_animated 无） ----------
if not me.uv_layers:
    me.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("[stageH_lh] smart_uv done")
else:
    print(f"[stageH_lh] uv exists ({len(me.uv_layers)} layer)")

# ---------- 1. 顶点数据 ----------
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
nrm = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("normal", nrm)
N = nrm.reshape(-1, 3)
vmin = P.min(axis=0); vmax = P.max(axis=0)
span = np.maximum(vmax - vmin, 1e-6)
print(f"[stageH_lh] verts={len(me.vertices)} vmin={np.round(vmin,3)} vmax={np.round(vmax,3)}")

def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# ---------- 2. hair 部件调色（v3 紫发，杜绝串色） ----------
PAL_HAIR = srgb2lin([0.48, 0.24, 0.35])   # 玫瑰紫
PAL_HAIR2 = srgb2lin([0.55, 0.28, 0.40])  # 发梢稍亮

def is_hair(vert_z, vert_x, vert_y):
    """hair 区：z>0.78 整头 + 垂肩辫子（y<-0.02 侧前）+ 后发 bob"""
    ax = np.abs(vert_x)
    z = vert_z; y = vert_y
    top = z > 0.78
    braid_front = (z > 0.50) & (ax >= 0.045) & (ax < 0.125) & (y < 0.02)
    back_bob = (z > 0.72) & (z <= 0.85) & (y > 0.02) & (ax > 0.028) & (ax < 0.095)
    bangs = (z >= 0.885) & (z < 0.965) & (y < -0.045) & (ax < 0.075)
    return top | braid_front | back_bob | bangs

hair_mask = is_hair(P[:, 2], P[:, 0], P[:, 1]) if FIX_HAIR else np.zeros(len(P), bool)
print(f"[stageH_lh] hair verts={int(hair_mask.sum())} / {len(P)}")

# ---------- 3. 立绘加载 ----------
art = {}
for tag, path in (("front", ART_FRONT), ("back", ART_BACK)):
    img = bpy.data.images.load(path)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    px = buf.reshape(h, w, 4)[::-1]  # 图顶在前
    if img.channels == 4 and float(px[..., 3].min()) < 0.5:
        valid = px[..., 3] > 0.5
    else:
        bg = np.median(px[:, :12, :3], axis=1)
        diff = np.abs(px[..., :3] - bg[:, None, :]).sum(axis=2)
        valid = diff > 0.15
    ys, xs = np.where(valid)
    xa, xb = np.percentile(xs, [2, 98]); ya, yb = np.percentile(ys, [1, 99])
    art[tag] = {"px": px, "w": w, "h": h, "bbox": (float(xa), float(xb), float(ya), float(yb)), "valid": valid}
    img.name = f"artH_lh_{tag}"
    print(f"[stageH_lh] art_{tag} {w}x{h} bbox={tuple(round(v,1) for v in (xa,xb,ya,yb))} validpx={int(valid.sum())}")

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
    return np.array([0.5, 0.5, 0.5]), False

# ---------- 4. 逐顶点投影 + front/back 混合 ----------
nx_front = (P[:, 0] - vmin[0]) / span[0]
nx_back = (vmax[0] - P[:, 0]) / span[0]
nz = (P[:, 2] - vmin[2]) / span[2]
w_front = N[:, 1] * 0.5 + 0.5  # ny∈[-1,1] → [0,1]

vert_color = np.zeros((len(P), 3))
n_front = n_back = n_miss = 0
for i in range(len(P)):
    if hair_mask[i]:
        # 发梢按 z 微亮
        vert_color[i] = PAL_HAIR2 if P[i, 2] < 0.60 else PAL_HAIR
        continue
    cf, okf = sample_view("front", nx_front[i], nz[i])
    cb, okb = sample_view("back", nx_back[i], nz[i])
    w = w_front[i]
    if okf and okb:
        c = cf * w + cb * (1 - w)
        n_front += 1
    elif okf:
        c = cf; n_front += 1
    elif okb:
        c = cb; n_back += 1
    else:
        c = cf; n_miss += 1
    vert_color[i] = srgb2lin(c)
print(f"[stageH_lh] sampled front={n_front} back={n_back} miss={n_miss}")

# ---------- 5. 顶点色 → CORNER 域 → EMIT 烘到 UV 图 ----------
# 投影色先落到顶点色属性，让 Blender 烘焙时自己按 UV 插值到图。
# 直接按 UV 像素 paint 会丢精度（顶点密度 < 图分辨率）+ 边界漏空隙。
nv = len(me.vertices)
layer = me.color_attributes.get("isl") or me.color_attributes.new(
    name="isl", type="FLOAT_COLOR", domain="CORNER")
corner_color = np.zeros((len(me.loops), 4))
corner_color[:, 3] = 1.0
lvi_tmp = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", lvi_tmp)
corner_color[:, :3] = vert_color[lvi_tmp]
layer.data.foreach_set("color", corner_color.reshape(-1))
print("[vcol] CORNER 域顶点色已写")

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

img_bake_t = bpy.data.images.new("luhua_bake_v6", RES, RES)
img_ao = bpy.data.images.new("luhua_ao_v6", RES, RES)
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
img_bake_t.name = "luhua_basecolor_v6"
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
cam_data = bpy.data.cameras.new("prevH_lh")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
from mathutils import Vector
for tag, loc in [("front", (0.0, -2.2, 0.55)), ("side", (2.2, 0.0, 0.55)), ("back", (0.0, 2.2, 0.55))]:
    cam = bpy.data.objects.new("prevH_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"v6_{tag}.png")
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
print("[stageH_lh] saved ->", OUT_BLEND, OUT_GLB, os.path.getsize(OUT_GLB), "bytes")
