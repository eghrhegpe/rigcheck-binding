# 一次性：把 MTL 五槽材质重建到 stageB.blend 的 Body 上，导带贴图 GLB
import bpy, os, sys
argv = sys.argv[sys.argv.index("--")+1:]
BLEND, MTL_DIR, OUT = argv[0], argv[1], argv[2]
bpy.ops.wm.open_mainfile(filepath=BLEND)
mesh = max((o for o in bpy.data.objects if o.type=='MESH'), key=lambda o: len(o.data.vertices))
mesh.name = "Body"
# 读 MTL
mtl = open(os.path.join(MTL_DIR, [f for f in os.listdir(MTL_DIR) if f.endswith('.mtl')][0]), encoding='utf-8').read()
slots = {}
cur=None
for line in mtl.splitlines():
    p=line.strip().split()
    if not p: continue
    if p[0]=='newmtl': cur=p[1]; slots[cur]={}
    elif cur and p[0] in ('map_Kd','map_Kn','map_Pr','map_Pm','map_Bump'):
        slots[cur][p[0]] = os.path.join(MTL_DIR, p[1]) if not os.path.isabs(p[1]) else p[1]
mat = bpy.data.materials.new("tripo_pbr")
mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
def img(path, colorspace):
    tx = bpy.data.images.load(path); tx.colorspace_settings.name = colorspace
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = tx; return n
base = slots[list(slots)[0]]
nt.links.new(img(base['map_Kd'],'sRGB').outputs['Color'], bsdf.inputs['Base Color'])
if 'map_Kn' in base:
    n = nt.links.new(img(base['map_Kn'],'Non-Color').outputs['Color'], bsdf.inputs['Normal'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(img(base['map_Kn'],'Non-Color').outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
if 'map_Pr' in base: nt.links.new(img(base['map_Pr'],'Non-Color').outputs['Color'], bsdf.inputs['Roughness'])
if 'map_Pm' in base: nt.links.new(img(base['map_Pm'],'Non-Color').outputs['Color'], bsdf.inputs['Metallic'])
mesh.data.materials.clear(); mesh.data.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO', export_def_bones=True)
print("ATTACH|done ->", OUT)
