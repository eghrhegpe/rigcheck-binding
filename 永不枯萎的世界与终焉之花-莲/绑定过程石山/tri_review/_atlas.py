# -*- coding: utf-8 -*-
"""Step B: pack the 103 per-part UVs into ONE atlas, resample the per-part textures into it, write GLB."""
import json, struct, os, math, io, sys, zlib, colorsys, re
import numpy as np
from PIL import Image

BASE = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型"
OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
SRC  = os.path.join(BASE, "莲-水手服三角面_贴图.glb")
IMGD = os.path.join(OUT, "src_tex")
ATLAS = 4096

def read_glb(p):
    data=open(p,'rb').read(); off=12; chunks={}
    while off<len(data):
        clen,ctype=struct.unpack('<II',data[off:off+8]); chunks[ctype]=data[off+8:off+8+clen]
        off+=8+clen+((4-(clen%4))%4 if clen%4 else 0)
    return json.loads(chunks[0x4E4F534A].decode('utf-8')), chunks.get(0x004E4942,b'')

CT={5120:('b',1),5121:('B',1),5122:('h',2),5123:('H',2),5125:('I',4),5126:('f',4)}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc_data(j,bc,idx):
    a=j['accessors'][idx]; bv=j['bufferViews'][a['bufferView']]
    fmt,size=CT[a['componentType']]; n=NC[a['type']]
    stride=bv.get('byteStride') or size*n
    base=bv.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<'+fmt*n,bc,base+k*stride) for k in range(a['count'])]

j,bc=read_glb(SRC)
name_of={}
for n in j['nodes']:
    if 'mesh' in n: name_of[n['mesh']]=n['name']

# image index -> part name (image.name contains tripo_part_N)
img_part={}
for ii,im in enumerate(j['images']):
    mm=re.search(r'(tripo_part_\d+)', im.get('name',''))
    if mm: img_part[ii]=mm.group(1)

mat_part={}
for mi,m in enumerate(j['materials']):
    t=m.get('pbrMetallicRoughness',{}).get('baseColorTexture',{}).get('index')
    if t is None: continue
    srcidx=j['textures'][t]['source']
    if srcidx in img_part: mat_part[mi]=img_part[srcidx]
print("MAT_PART", len(mat_part))

parts=[]
for mi,m in enumerate(j['meshes']):
    pr=m['primitives'][0]
    idx=[v[0] for v in acc_data(j,bc,pr['indices'])]
    uv=np.array(acc_data(j,bc,pr['attributes']['TEXCOORD_0']),dtype=np.float32)
    parts.append(dict(mi=mi,name=name_of.get(mi,'?'),uv=uv,part=mat_part.get(pr.get('material'))))
print("PARTS",len(parts),"with_tex",sum(1 for p in parts if p['part']))

for p in parts:
    p['umin'],p['vmin']=p['uv'].min(axis=0); p['umax'],p['vmax']=p['uv'].max(axis=0)
    p['uw']=max(p['umax']-p['umin'],1e-6); p['vh']=max(p['vmax']-p['vmin'],1e-6)

total_area=sum(p['uw']*p['vh'] for p in parts)
s_global=math.sqrt((ATLAS*ATLAS*0.72)/total_area)
print("GLOBAL_SCALE",round(s_global,4))
for p in parts:
    p['bw']=max(1,int(math.ceil(p['uw']*s_global))); p['bh']=max(1,int(math.ceil(p['vh']*s_global)))
    p['sx']=p['bw']/p['uw']; p['sy']=p['bh']/p['vh']

order=sorted(range(len(parts)), key=lambda i:(-parts[i]['bh'], parts[i]['bw']))
PAD=3; x=0; y=0; shelf=0
for i in order:
    p=parts[i]
    if x+p['bw']+PAD>ATLAS:
        x=0; y+=shelf+PAD; shelf=0
    p['ox']=x; p['oy']=y
    x+=p['bw']+PAD; shelf=max(shelf,p['bh'])
print("ATLAS_USED", y+shelf, "of", ATLAS)

atlas=np.zeros((ATLAS,ATLAS,3),dtype=np.uint8)
guide=np.zeros((ATLAS,ATLAS,3),dtype=np.uint8)
for i,p in enumerate(parts):
    if p['part']:
        src=np.array(Image.open(os.path.join(IMGD,p['part']+".png")).convert("RGB"))
        sh,sw=src.shape[:2]
        xs=(np.arange(p['bw'])+0.5)/p['sx']+p['umin']
        ys=(np.arange(p['bh'])+0.5)/p['sy']+p['vmin']
        sx=np.clip((xs*sw).astype(np.int32),0,sw-1); sy=np.clip((ys*sh).astype(np.int32),0,sh-1)
        atlas[p['oy']:p['oy']+p['bh'], p['ox']:p['ox']+p['bw']]=src[np.ix_(sy,sx)]
    h=(i*0.618033988749895)%1.0
    r,g,b=colorsys.hsv_to_rgb(h,0.6,0.9)
    guide[p['oy']:p['oy']+p['bh'], p['ox']:p['ox']+p['bw']]=(int(r*255),int(g*255),int(b*255))
Image.fromarray(atlas).save(os.path.join(OUT,"atlas_resampled.png"))
Image.fromarray(guide).save(os.path.join(OUT,"atlas_parts_guide.png"))
print("SAVED atlas_resampled.png + atlas_parts_guide.png")

newuv={}
for p in parts:
    u=(p['uv'][:,0]-p['umin'])*p['sx']+p['ox']
    v=1.0-((p['uv'][:,1]-p['vmin'])*p['sy']+p['oy'])/ATLAS
    newuv[p['name']]=np.stack([u,v],axis=1).astype(np.float32)

def png_bytes(rgb):
    h,w=rgb.shape[:2]
    raw=b"".join(b"\x00"+rgb[y].tobytes() for y in range(h))
    def chunk(t,d):
        c=t+d; return struct.pack(">I",len(d))+c+struct.pack(">I",zlib.crc32(c)&0xffffffff)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
            +chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b""))
pb=png_bytes(atlas)

newj=json.loads(json.dumps(j))
buf=bytearray(); views=[]
def add_view(data):
    while len(buf)%4: buf.append(0)
    off=len(buf); buf.extend(data)
    views.append({"buffer":0,"byteOffset":off,"byteLength":len(data)})
    return len(views)-1
img_bv=add_view(pb)
newj["images"]=[{"bufferView":img_bv,"mimeType":"image/png","name":"atlas"}]
newj["textures"]=[{"sampler":0,"source":0}]
newj["samplers"]=[{"magFilter":9729,"minFilter":9987}]
newj["materials"]=[{"name":"atlas_mat","doubleSided":True,
    "pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicFactor":0.0,"roughnessFactor":0.9}}]

newaccs=list(j['accessors']); newviews=list(j['bufferViews'])
meshs=[]
for p in parts:
    src_mesh=j['meshes'][p['mi']]
    pr=src_mesh['primitives'][0]
    nv=newuv[p['name']]
    newviews.append(add_view(nv.tobytes()))
    newaccs.append({"bufferView":len(newviews)-1,"componentType":5126,"count":len(nv),"type":"VEC2"})
    uvidx=len(newaccs)-1
    np_=dict(pr); np_['material']=0
    np_['attributes']=dict(pr['attributes']); np_['attributes']['TEXCOORD_0']=uvidx
    meshs.append({"name":p['name'],"primitives":[np_]})
newj['meshes']=meshs
newj['accessors']=newaccs
newj['bufferViews']=newviews
newj['buffers']=[{"byteLength":len(buf)}]
nodes=[{"name":"ROOT","children":[1+i for i in range(len(meshs))]}]
for i,m in enumerate(meshs): nodes.append({"name":m["name"],"mesh":i})
newj['nodes']=nodes
newj['scenes']=[{"nodes":[0]}]; newj['scene']=0

js=json.dumps(newj,separators=(',',':')).encode('utf-8')
def chunk(typ,data):
    return struct.pack("<I",len(data))+typ+data+struct.pack("<I",zlib.crc32(typ+data)&0xffffffff)
total=12+8+len(js)+8+len(buf)
glb=b"glTF"+struct.pack("<I",2)+struct.pack("<I",total)+b"JSON"+js+b"BIN"+struct.pack("<I",len(buf))+bytes(buf)
open(os.path.join(OUT,"lian_tri_atlas.glb"),"wb").write(glb)
print("SAVED lian_tri_atlas.glb", len(glb))
print("DONE")
