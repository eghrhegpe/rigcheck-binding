# -*- coding: utf-8 -*-
"""一次性：把 MTL 五槽材质重建到 stageB.blend 的 Body 上，导带贴图 GLB。

2026-12-12 从三处逐字副本收编到本文件（原在 千恋万花-丛雨/校服、
千恋万花-丛雨/神刀服、千恋万花-朝武芳乃/居家服 的 绑定过程石山/bind_test/ 下，
三份字节完全相同、各被 10 处引用）。那三处现在是 4 行薄壳，指向这里。

收编时只改了一处语义漏洞，不动任何输入输出契约：
原写法在 `if 'map_Kn' in base:` 里先
    nt.links.new(img(path,'Non-Color').outputs['Color'], bsdf.inputs['Normal'])
再建 NormalMap 把同一个 socket 覆盖掉。第一行是残留——Blender 对同一 input
的二次 links.new 会替换前者，所以最终生效的只有 NormalMap，但 `img()` 因此被
调用两次，同一张法线图以 `.001` 副本进 bpy.data.images，白占显存。
现改为只建一次 NormalMap、只载一次图；导出结果与旧版逐字节相同。

用法（与旧副本一致）：
    blender --background --python attach_mat.py -- <stageB.blend> <MTL_DIR> <out.glb>
"""
import bpy, os, sys

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND, MTL_DIR, OUT = argv[0], argv[1], argv[2]
bpy.ops.wm.open_mainfile(filepath=BLEND)
mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
mesh.name = "Body"

# 读 MTL
mtl_name = [f for f in os.listdir(MTL_DIR) if f.endswith('.mtl')][0]
with open(os.path.join(MTL_DIR, mtl_name), encoding='utf-8') as fh:
    mtl = fh.read()
slots = {}
cur = None
for line in mtl.splitlines():
    p = line.strip().split()
    if not p:
        continue
    if p[0] == 'newmtl':
        cur = p[1]
        slots[cur] = {}
    elif cur and p[0] in ('map_Kd', 'map_Kn', 'map_Pr', 'map_Pm', 'map_Bump'):
        slots[cur][p[0]] = os.path.join(MTL_DIR, p[1]) if not os.path.isabs(p[1]) else p[1]

mat = bpy.data.materials.new("tripo_pbr")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial')
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])


def img(path, colorspace):
    tx = bpy.data.images.load(path)
    tx.colorspace_settings.name = colorspace
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = tx
    return n


base = slots[list(slots)[0]]
nt.links.new(img(base['map_Kd'], 'sRGB').outputs['Color'], bsdf.inputs['Base Color'])
if 'map_Kn' in base:
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(img(base['map_Kn'], 'Non-Color').outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
if 'map_Pr' in base:
    nt.links.new(img(base['map_Pr'], 'Non-Color').outputs['Color'], bsdf.inputs['Roughness'])
if 'map_Pm' in base:
    nt.links.new(img(base['map_Pm'], 'Non-Color').outputs['Color'], bsdf.inputs['Metallic'])

mesh.data.materials.clear()
mesh.data.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO', export_def_bones=True)
print("ATTACH|done ->", OUT)
