# -*- coding: utf-8 -*-
"""图集版(交付件本体): lian_tri_animated.blend(焊接单网格, 103 材质, 已绑+已动画)
   -> 原地货架打包 103 件 UV 进一张 4096 图集 + 103 源贴图重采样 + 归一化重 UV
   -> 1 材质 1 图。几何/骨架/权重/动画原样保留(只改 UV 坐标空间与材质)。
   源贴图 = 103 个材质槽里已接的 Tripo 图(交付件现成)。
"""
import bpy, sys, os, math, shutil
import numpy as np

ASSET = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲"
W     = ASSET + r"\.work\atlas_bind"
SRCB  = ASSET + r"\绑定成品\lian_tri_animated.blend"
OUTB  = W + r"\lian_tri_atlas_animated.blend"
OUTG  = W + r"\lian_tri_atlas_animated.glb"
ATLAS = 4096
PAD   = 4

bpy.ops.wm.open_mainfile(filepath=SRCB)
mesh = bpy.data.objects["LianBody"]
rig  = bpy.data.objects["Lian_Rig"]
n_mats = len(mesh.material_slots)
print("SRC|mats=%d verts=%d joints=%d acts=%s" % (
    n_mats, len(mesh.data.vertices), len(rig.data.bones), [a.name for a in bpy.data.actions]))

uvl = mesh.data.uv_layers.active

# --- 1) 逐件(material_index) loop 区间 + UV 包围盒(join 产物逐件连续) ---
loop_by_mat = {}
for f in mesh.data.polygons:
    loop_by_mat.setdefault(f.material_index, []).extend(f.loop_indices)
all_uv = np.zeros(len(mesh.data.loops)*2, np.float32)
uvl.data.foreach_get("uv", all_uv.ravel()); all_uv = all_uv.reshape(-1,2)
info = []
for mi in range(n_mats):
    li = np.array(loop_by_mat[mi], dtype=np.int64)
    uv = all_uv[li]
    info.append(dict(mi=mi, loopidx=li,
                     umin=float(uv[:,0].min()), vmin=float(uv[:,1].min()),
                     uw=max(float(uv[:,0].max()-uv[:,0].min()),1e-6),
                     vh=max(float(uv[:,1].max()-uv[:,1].min()),1e-6)))
print("PACK|pieces=%d total_loops=%d" % (n_mats, sum(len(x['loopidx']) for x in info)))

# --- 2) 货架打包: 按件 UV 宽高比缩放进 4096 ---
tot = sum(x['uw']*x['vh'] for x in info)
sg = math.sqrt((ATLAS*ATLAS*0.72)/tot)
for x in info:
    x['bw'] = max(1, int(math.ceil(x['uw']*sg)))
    x['bh'] = max(1, int(math.ceil(x['vh']*sg)))
    x['sx'] = x['bw']/x['uw']; x['sy'] = x['bh']/x['vh']
order = sorted(range(n_mats), key=lambda i: (-info[i]['bh'], info[i]['bw']))
xpos=0; ypos=0; sh=0
for i in order:
    d = info[i]
    if xpos + d['bw'] + PAD > ATLAS: xpos=0; ypos += sh + PAD; sh=0
    d['ox']=xpos; d['oy']=ypos
    xpos += d['bw']+PAD; sh = max(sh, d['bh'])
print("PACK|used %d of %d" % (ypos+sh, ATLAS))

# --- 3) 源贴图重采样进图集(每个材质槽现读当前接的图) ---
atlas = np.zeros((ATLAS, ATLAS, 4), dtype=np.float32)
n_src = 0
for x in info:
    slot = mesh.material_slots[x['mi']]
    mt = slot.material
    # 找该材质接的 TexImage 节点
    src_img = None
    if mt and mt.use_nodes:
        for nd in mt.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image: src_img = nd.image; break
    if src_img is None: continue
    img = bpy.data.images.get(src_img.name) or src_img
    w,h = img.size
    if w==0 or h==0: continue
    px = np.empty(w*h*4, np.float32); img.pixels.foreach_get(px)
    src = px.reshape(h,w,4)               # row0 = BOTTOM(Blender 序)
    xs = (np.arange(x['bw'])+0.5)/x['sx'] + x['umin']
    ys = (np.arange(x['bh'])+0.5)/x['sy'] + x['vmin']
    sx = np.clip((xs*w).astype(np.int32), 0, w-1)
    sy = np.clip((ys*h).astype(np.int32), 0, h-1)
    atlas[x['oy']:x['oy']+x['bh'], x['ox']:x['ox']+x['bw'], :3] = src[np.ix_(sy,sx)][:,:,:3]
    n_src += 1
atlas[:,:,3] = 1.0
tmp = bpy.data.images.new("atlas_tmp", ATLAS, ATLAS, alpha=False)
tmp.pixels.foreach_set(atlas.ravel())
tmp.filepath_raw = W + r"\atlas_final.png"; tmp.file_format="PNG"; tmp.save()
bpy.data.images.remove(tmp)
aimg = bpy.data.images.load(W + r"\atlas_final.png", check_existing=True)
aimg.colorspace_settings.name = "sRGB"
print("ATLAS|resampled %d/%d pieces -> atlas_final.png" % (n_src, n_mats))

# --- 4) 归一化重 UV(每件的 loop 重写到图集内 0-1; 用旧 all_uv 算新值) ---
uv_cat = np.zeros((len(mesh.data.loops), 2), np.float32)
for x in info:
    old = all_uv[x['loopidx']]
    nu = np.stack([
        (x['ox'] + (old[:,0]-x['umin'])*x['sx'])/ATLAS,
        (x['oy'] + (old[:,1]-x['vmin'])*x['sy'])/ATLAS], axis=1)
    uv_cat[x['loopidx']] = nu
uvl.data.foreach_set("uv", uv_cat.ravel())
mesh.data.update()
chk = np.zeros(len(mesh.data.loops)*2, np.float32); uvl.data.foreach_get("uv", chk.ravel())
print("UV|range", round(float(chk[::2].min()),5), round(float(chk[::2].max()),5),
      round(float(chk[1::2].min()),5), round(float(chk[1::2].max()),5))

# --- 5) 全 slot 指向 atlas_mat + 清面 material_index -> 单 primitive ---
mat = bpy.data.materials.get("atlas_mat") or bpy.data.materials.new("atlas_mat")
mat.use_nodes = True
nt = mat.node_tree
bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
tex = nt.nodes.get("ATLAS_TEX") or nt.nodes.new("ShaderNodeTexImage")
tex.name="ATLAS_TEX"; tex.image = aimg; tex.extension = "EXTEND"
if bsdf: nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
mesh.data.materials.clear()
mesh.data.materials.append(mat)
for f in mesh.data.polygons: f.material_index = 0
try: aimg.pack()
except Exception as e: print("PACK|", e)
print("MAT|slots=%d faces_reindexed" % len(mesh.data.materials))

# --- 6) 导出 ---
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUTG, export_format="GLB", use_selection=True,
    export_def_bones=True, export_apply=False, export_skins=True, export_yup=True,
    export_animation_mode="ACTIONS", export_image_format="AUTO")
bpy.ops.wm.save_as_mainfile(filepath=OUTB)
print("OUT|glb=%dB blend=%s" % (os.path.getsize(OUTG), OUTB))
