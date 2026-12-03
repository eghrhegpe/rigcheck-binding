# -*- coding: utf-8 -*-
"""Step A: extract the 103 per-part baseColor textures, keyed by part name (image name contains it)."""
import json, struct, os, io, re, sys
from PIL import Image

BASE = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型"
OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
SRC  = os.path.join(BASE, "莲-水手服三角面_贴图.glb")
IMGD = os.path.join(OUT, "src_tex")
os.makedirs(IMGD, exist_ok=True)

def read_glb(p):
    data=open(p,'rb').read(); off=12; chunks={}
    while off<len(data):
        clen,ctype=struct.unpack('<II',data[off:off+8]); chunks[ctype]=data[off+8:off+8+clen]
        off+=8+clen+((4-(clen%4))%4 if clen%4 else 0)
    return json.loads(chunks[0x4E4F534A].decode('utf-8')), chunks.get(0x004E4942,b'')

j,bc=read_glb(SRC)
sizes={}
for im in j['images']:
    bv=j['bufferViews'][im['bufferView']]
    b=bv.get('byteOffset',0)+im.get('byteOffset',0)
    ln=bv['byteLength']-im.get('byteOffset',0)
    m=re.search(r'(tripo_part_\d+)', im.get('name',''))
    if not m: print("SKIP",im.get('name')); continue
    nm=m.group(1)
    img=Image.open(io.BytesIO(bc[b:b+ln])).convert("RGB")
    img.save(os.path.join(IMGD, nm+".png"))
    sizes[nm]=list(img.size)
print("EXTRACTED",len(sizes))
json.dump(sizes, open(os.path.join(OUT,"_src_tex_sizes.json"),"w"))
print("DONE")
