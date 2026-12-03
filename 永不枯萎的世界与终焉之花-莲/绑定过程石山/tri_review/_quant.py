# -*- coding: utf-8 -*-
"""Quantify the fragmentation gap between the two routes.
Triangle route: per-part UVs from the source GLB -> island count + per-part island counts.
Quad route: measured from uv-layout.png wire components (11).
Also: how much atlas area does each part get (i.e. texel density) in each route."""
import bpy, os, math, collections
import numpy as np

OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]

total_isl=0; rows=[]
for o in objs:
    me=o.data
    # island count via edge-loop union on this object alone
    n=len(me.loops)
    parent=list(range(n))
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def uni(x,y):
        rx,ry=find(x),find(y)
        if rx!=ry: parent[rx]=ry
    ec=collections.defaultdict(list)
    for p in me.polygons:
        ls=list(p.loop_indices)
        for k in range(len(ls)):
            a=ls[k]; b=ls[(k+1)%len(ls)]
            va=me.loops[a].vertex_index; vb=me.loops[b].vertex_index
            ec[(min(va,vb),max(va,vb))].append((a,b))
    for k,lst in ec.items():
        for i in range(1,len(lst)):
            uni(lst[0][0],lst[i][0]); uni(lst[0][1],lst[i][1])
    comp=collections.defaultdict(int)
    for i in range(n): comp[find(i)]+=1
    nl=len(comp)
    total_isl+=nl
    uvl=me.uv_layers.active
    uv=np.zeros((n,2),dtype=np.float32); uvl.data.foreach_get("uv",uv.ravel())
    rows.append((o.name, len(me.polygons), nl, float(uv[:,0].max()-uv[:,0].min()), float(uv[:,1].max()-uv[:,1].min())))

print("TRI_ROUTE_TOTAL_ISLANDS", total_isl)
print("TRI_ROUTE_PARTS", len(rows))
rows.sort(key=lambda r:-r[2])
print("TOP_ISLAND_PARTS")
for r in rows[:12]:
    print("  %-18s tris=%-6d islands=%-5d u_span=%.3f v_span=%.3f" % r)
hist=collections.Counter()
for r in rows:
    b = 1 if r[2]<=1 else (10 if r[2]<=10 else (50 if r[2]<=50 else (200 if r[2]<=200 else 999)))
    hist[b]+=1
print("ISLAND_HIST(1,<=10,<=50,<=200,>200)", dict(hist))
print("PARTS_OVER_200", sum(1 for r in rows if r[2]>200))
print("DONE")
