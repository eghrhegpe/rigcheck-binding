# -*- coding: utf-8 -*-
"""Render atlas UV layout to PNG using pure numpy + Blender image save (no PIL)."""
import bpy, os, sys, math, json, collections
import numpy as np

OUT = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
BLEND = os.path.join(OUT,"lian_tri_atlas.blend")
TEX = 1024

bpy.ops.wm.open_mainfile(filepath=BLEND)
obj = bpy.data.objects["lian_tri"]
me = obj.data
uvl = me.uv_layers["UVMap"]

npoly=len(me.polygons)
uv=np.zeros((npoly,3,2),dtype=np.float32)
for pi,p in enumerate(me.polygons):
    for k,l in enumerate(p.loop_indices):
        uv[pi,k]=uvl.data[l].uv

parent=list(range(npoly))
def find(x):
    while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
    return x
def uni(x,y):
    rx,ry=find(x),find(y)
    if rx!=ry: parent[rx]=ry
edge_faces=collections.defaultdict(list)
for pi,p in enumerate(me.polygons):
    ls=list(p.loop_indices)
    for k in range(len(ls)):
        a=ls[k]; b=ls[(k+1)%len(ls)]
        va=me.loops[a].vertex_index; vb=me.loops[b].vertex_index
        edge_faces[(min(va,vb),max(va,vb))].append(pi)
for key,lst in edge_faces.items():
    for k in range(1,len(lst)):
        uni(lst[0],lst[k])
fid=np.array([find(i) for i in range(npoly)])
nisl=len(set(fid.tolist()))
print("ISLANDS",nisl)

def hsv_to_rgb(h,s,v):
    i=int(h*6.0); f=h*6.0-i
    p=v*(1-s); q=v*(1-f*s); t=v*(1-(1-f)*s)
    i=i%6
    if i==0: r,g,b=v,t,p
    elif i==1: r,g,b=q,v,p
    elif i==2: r,g,b=p,v,t
    elif i==3: r,g,b=p,q,v
    elif i==4: r,g,b=t,p,v
    else: r,g,b=v,p,q
    return r,g,b

rng=np.random.RandomState(7)
colors=np.zeros((nisl,3),dtype=np.float32)
for i in range(nisl):
    h=(i*0.618033988749895)%1.0
    s=0.45+0.35*rng.rand(); v=0.55+0.40*rng.rand()
    colors[i]=hsv_to_rgb(h,s,v)

# rasterize triangles with barycentric fill (numpy, vectorized per-face is slow; do scanline via barycentric)
def rasterize(face_colors, size, bg):
    img=np.zeros((size,size,3),dtype=np.float32)
    img[:,:,:]=bg
    for pi in range(npoly):
        p0=uv[pi,0]; p1=uv[pi,1]; p2=uv[pi,2]
        x0,y0=p0[0]*size,(1-p0[1])*size
        x1,y1=p1[0]*size,(1-p1[1])*size
        x2,y2=p2[0]*size,(1-p2[1])*size
        minx=max(0,int(min(x0,x1,x2))); maxx=min(size-1,int(max(x0,x1,x2))+1)
        miny=max(0,int(min(y0,y1,y2))); maxy=min(size-1,int(max(y0,y1,y2))+1)
        if minx>maxx or miny>maxy: continue
        xs=np.arange(minx,maxx+1)+0.5; ys=np.arange(miny,maxy+1)+0.5
        gx,gy=np.meshgrid(xs,ys)
        d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-9: continue
        l0=((y1-y2)*(gx-x2)+(x2-x1)*(gy-y2))/d
        l1=((y2-y0)*(gx-x2)+(x0-x2)*(gy-y2))/d
        l2=1.0-l0-l1
        m=(l0>=0)&(l1>=0)&(l2>=0)
        if not m.any(): continue
        c=face_colors[fid[pi]]
        sub=img[miny:maxy+1,minx:maxx+1]
        sub[m]=c
    return img

img=rasterize(colors,TEX,(24/255,24/255,28/255))
bpy.data.images.new("atlas",TEX,TEX,alpha=False)
bi=bpy.data.images["atlas"]
bi.pixels.foreach_set(np.concatenate([img[::-1].reshape(-1,1),np.ones((TEX*TEX,1),dtype=np.float32)],axis=1).ravel())
bi.filepath_raw=os.path.join(OUT,"atlas_island.png"); bi.file_format="PNG"; bi.save()
print("SAVED atlas_island.png")

# wireframe: draw island outlines in black on white
img2=np.ones((TEX,TEX,3),dtype=np.float32)
for pi in range(npoly):
    for k in range(3):
        a=uv[pi,k]; b=uv[pi,(k+1)%3]
        x0,y0=a[0]*TEX,(1-a[1])*TEX; x1,y1=b[0]*TEX,(1-b[1])*TEX
        n=int(max(abs(x1-x0),abs(y1-y0)))+1
        for t in range(n+1):
            xx=int(x0+(x1-x0)*t/n); yy=int(y0+(y1-y0)*t/n)
            if 0<=xx<TEX and 0<=yy<TEX:
                img2[yy,xx]=[0,0,0]
bpy.data.images.new("wire",TEX,TEX,alpha=False)
bw=bpy.data.images["wire"]
bw.pixels.foreach_set(np.concatenate([img2[::-1].reshape(-1,1),np.ones((TEX*TEX,1),dtype=np.float32)],axis=1).ravel())
bw.filepath_raw=os.path.join(OUT,"atlas_wire.png"); bw.file_format="PNG"; bw.save()
print("SAVED atlas_wire.png")
np.save(os.path.join(OUT,"_fid.npy"),fid)
np.save(os.path.join(OUT,"_atlas_uv.npy"),uv)
print("DONE")
