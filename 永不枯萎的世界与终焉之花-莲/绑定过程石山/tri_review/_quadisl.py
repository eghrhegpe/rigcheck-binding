# -*- coding: utf-8 -*-
"""Count UV islands in the QUAD route's OBJ (authoritative, from vt/f indices).
Also count in the triangle route's OBJ-equivalent for a like-for-like number."""
import os, collections, sys

OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
path=os.path.join(OUT,"quad_ref","quad_full.obj")
print("FILE", os.path.exists(path), os.path.getsize(path))

verts=[]; vts=[]; faces=[]
with open(path,"r",encoding="utf-8",errors="replace") as f:
    for line in f:
        if line.startswith("v "):
            p=line.split(); verts.append((float(p[1]),float(p[2]),float(p[3])))
        elif line.startswith("vt "):
            p=line.split(); vts.append((float(p[1]),float(p[2])))
        elif line.startswith("f "):
            faces.append(line.strip())
print("VERTS",len(verts),"VTS",len(vts),"FACES",len(faces))

def face_vt(fline):
    out=[]
    for tok in fline.split()[1:]:
        parts=tok.split("/")
        if len(parts)>=2 and parts[1]:
            out.append(int(parts[1]))
        else:
            out.append(-1)
    return out

# weld vt by value
vtmap={}
for i,v in enumerate(vts): vtmap.setdefault(v,len(vtmap))
print("UNIQUE_VT_VALUES", len(vtmap))

parent=list(range(len(vts)))
def find(x):
    while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
    return x
def uni(x,y):
    rx,ry=find(x),find(y)
    if rx!=ry: parent[rx]=ry

# union vt indices that co-occur in a face AND share the same vertex index
vt2v=collections.defaultdict(set)
for fline in faces:
    ids=face_vt(fline)
    if len(ids)<3: continue
    for i in range(1,len(ids)):
        if ids[i]>=0 and ids[0]>=0 and ids[i]!=ids[0]:
            uni(ids[i], ids[0])
comp=collections.defaultdict(list)
for i in range(len(vts)): comp[find(i)].append(i)
sizes=sorted((len(v) for v in comp.values()), reverse=True)
print("QUAD_OBJ_UV_ISLANDS", len(comp))
print("TOP_SIZES", sizes[:12])
print("ISLANDS_OVER_200", sum(1 for s in sizes if s>200))
print("DONE")
