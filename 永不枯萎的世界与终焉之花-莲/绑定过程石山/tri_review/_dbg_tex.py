# -*- coding: utf-8 -*-
import bpy, os, re, sys
OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"
IMGD = os.path.join(OUT,"src_tex")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.data.objects if o.type=="MESH"]
print("N_IMAGES", len(bpy.data.images))
for i in list(bpy.data.images)[:5]:
    print("IMG", repr(i.name), i.filepath)
files=os.listdir(IMGD)
print("N_FILES", len(files), files[:3])
# build lookup: tripo_part_N -> file
lut={}
for f in files:
    m=re.search(r"(tripo_part_\d+)", f)
    if m: lut[m.group(1)]=os.path.join(IMGD,f)
print("LUT", len(lut))
# map object -> part via image name
hit=0
for o in objs:
    if not o.material_slots: continue
    m=o.material_slots[0].material
    if not (m and m.use_nodes): continue
    b=m.node_tree.nodes.get("Principled BSDF")
    if not b: continue
    if b.inputs["Base Color"].type!="TEX_IMAGE": 
        print("NOT_TEX", o.name, b.inputs["Base Color"].type); continue
    if not b.inputs["Base Color"].links: 
        print("NO_LINK", o.name); continue
    nd=b.inputs["Base Color"].links[0].from_node
    if not nd.image: continue
    mm=re.search(r"(tripo_part_\d+)", nd.image.name)
    key=mm.group(1) if mm else None
    if key and key in lut:
        hit+=1
    else:
        print("MISS", o.name, repr(nd.image.name), key)
print("HIT", hit)
print("DONE")
