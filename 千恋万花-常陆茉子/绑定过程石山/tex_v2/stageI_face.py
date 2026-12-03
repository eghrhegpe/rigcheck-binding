"""stageI_face.py — 脸/眼/嘴/红结 部件级精修（openagi peelParts 口径，茉子贴图 v3）

v6 的岛均值把脸/眼洗白了（openagi 结论：纯岛均值到头，下一步部件级）。
本段不做全模型重采样，只对四个部件区域把「模型部件框 → 原画部件框」直接映射，
逐 loop 投影取色（窗口 2-3px），其余区域保留 stageG 的岛色：
  脸（含刘海自动取到发色）: x[-0.065,0.065] z[0.775,0.905] → 原画 cols[228,352] rows[135,218]
  左右眼: z[0.842,0.888], |x| 0.012~0.062 → cols[243,297]/[299,353] rows[158,188]
  嘴: z[0.803,0.837] |x|<0.022 → cols[283,327] rows[193,212]
  红蝴蝶结: z[0.675,0.782] |x|<0.048 y>0.05 → cols[248,318] rows[268,308]
（原画像素框由 .work/tex_v2/art_head_grid.png 人工量出，576x1024 坐标）

跑法（cwd = 仓库根）：
  blender -b 千恋万花-常陆茉子/.work/tex_v2/matsuri_tex_v2.blend \
      --python 千恋万花-常陆茉子/.work/tex_v2/stageI_face.py -- \
      --out 千恋万花-常陆茉子/.work/tex_v2/matsuri_tex_v3.blend \
      --outdir 千恋万花-常陆茉子/.work/tex_v2
"""
import os
import sys
import json
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT_BLEND = os.path.abspath(opt("--out", ".work/tex_v2/matsuri_tex_v3.blend"))
OUTDIR = os.path.abspath(opt("--outdir", ".work/tex_v2"))
ASSET = os.path.abspath("千恋万花-常陆茉子")
ART_FRONT = os.path.join(ASSET, "校服-三视图/常陆茉子-校服-Tpose-正面.png")
RES = 2048

ob = bpy.data.objects["Matsuri_Body"]
me = ob.data

co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
P = co.reshape(-1, 3)
vmin = P.min(axis=0); vmax = P.max(axis=0)
span = np.maximum(vmax - vmin, 1e-6)

# ---------- 原画 ----------
img = bpy.data.images.load(ART_FRONT)
img.name = "art_front_fine"
w, h = img.size
buf = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(buf)
px = buf.reshape(h, w, 4)[::-1, :, :3]
bg = np.median(px[:, :12, :], axis=1)
valid = np.abs(px - bg[:, None, :]).sum(axis=2) > 0.15
print(f"[stageI] art {w}x{h} validpx={int(valid.sum())}")

def sample_px(u, v, rad):
    i0, i1 = max(0, int(v - rad)), min(h, int(v + rad) + 1)
    j0, j1 = max(0, int(u - rad)), min(w, int(u + rad) + 1)
    m = valid[i0:i1, j0:j1]
    if m.sum() < 2:
        return None
    return px[i0:i1, j0:j1][m].mean(axis=0)

def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# ---------- 部件框（模型世界坐标 → 原画像素框） ----------
PARTS = [
    # name, 判定 lambda(ctr), 模型框 (x0,x1,z0,z1), 原画框 (c0,c1,r0,r1), 采样半径
    # 第 2 轮：脸框 rows 135→150（跳过原画中央垂下的刘海尖，避免额头竖纹）；眼/嘴半径收到 1 抗糊
    ("eye_L", lambda c: -0.062 < c[0] < -0.012, (-0.062, -0.012, 0.842, 0.888), (243, 297, 158, 188), 1),
    ("eye_R", lambda c: 0.012 < c[0] < 0.062, (0.012, 0.062, 0.842, 0.888), (299, 353, 158, 188), 1),
    ("mouth", lambda c: abs(c[0]) < 0.022, (-0.022, 0.022, 0.803, 0.837), (283, 327, 193, 212), 1),
    ("bow",   lambda c: abs(c[0]) < 0.048 and c[1] > 0.05, (-0.048, 0.048, 0.675, 0.782), (248, 318, 268, 308), 3),
    ("face",  lambda c: abs(c[0]) < 0.065 and c[1] > 0.04, (-0.065, 0.065, 0.775, 0.905), (228, 352, 150, 218), 3),
]

corner_color = np.empty(len(me.loops) * 4)
me.color_attributes["isl"].data.foreach_get("color", corner_color)
cc = corner_color.reshape(-1, 4).copy()

lvi = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", lvi)

stats = {p[0]: 0 for p in PARTS}
for li in range(len(me.loops)):
    c = P[lvi[li]]
    for name, region, (mx0, mx1, mz0, mz1), (ac0, ac1, ar0, ar1), rad in PARTS:
        if mx0 < c[0] < mx1 and mz0 < c[2] < mz1 and region(c):
            nu = (c[0] - mx0) / (mx1 - mx0)
            nz = (c[2] - mz0) / (mz1 - mz0)
            col = sample_px(ac0 + nu * (ac1 - ac0), ar1 - nz * (ar1 - ar0), rad)
            if col is not None:
                cc[li, :3] = srgb2lin(col)
                cc[li, 3] = 1.0
                stats[name] += 1
            break   # 命中高优先部件（眼在脸之前）就停
print("[stageI] loops overridden:", stats)

me.color_attributes["isl"].data.foreach_set("color", cc.reshape(-1))
with open(os.path.join(OUTDIR, "face_loops_stats.json"), "w", encoding="utf-8") as fp:
    json.dump({"loops_overridden": stats, "total_loops": len(me.loops)}, fp)

# ---------- 材质：CORNER 色 → Emission（复刻 stageE/G 烘焙口径） ----------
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

img_tint = bpy.data.images.new("matsuri_tint_v3", RES, RES)
img_ao = bpy.data.images.new("matsuri_ao_v3", RES, RES)
uvnode = nt.nodes.new("ShaderNodeTexImage")
uvnode.image = img_tint
nt.nodes.active = uvnode
uvnode.select = True
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob

scene.cycles.bake_type = "EMIT"
bpy.ops.object.bake(type="EMIT", pass_filter={"COLOR"}, use_clear=True, margin=8)
print("[bake] tint v3 done")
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
img_tint.name = "matsuri_basecolor_v3"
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

# ---------- 预览（自发光，无灯场景） ----------
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
from mathutils import Vector
cam_data = bpy.data.cameras.new("pc")
for o in bpy.data.objects:
    o.hide_render = (o != ob)
for tag, loc in [("front", (0.0, 2.2, 0.55)), ("back", (0.0, -2.2, 0.55))]:
    cam = bpy.data.objects.new("pc_" + tag, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector((0.0, 0.0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.filepath = os.path.join(OUTDIR, f"v3_preview_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[v3preview]", scene.render.filepath)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("[stageI] saved ->", OUT_BLEND)
