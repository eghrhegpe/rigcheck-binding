# -*- coding: utf-8 -*-
"""Debug the atlas UV mapping: sample the atlas at each part's UV centroid and report the colour."""
import bpy, os, math, json
import numpy as np
OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"
IMGD = os.path.join(OUT,"src_tex")
ATLAS=4096

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
info=[]
for o in objs:
    uvl=o.data.uv_layers.active
    n=len(o.data.loops)
    uv=np.zeros((n,2),dtype=np.float32); uvl.data.foreach_get("uv",uv.ravel())
    info.append(dict(obj=o,uv=uv,src=os.path.join(IMGD,o.name+".png")))
for d in info:
    u=d["uv"]
    d["umin"],d["vmin"]=float(u[:,0].min()),float(u[:,1].min())
    d["umax"],d["vmax"]=float(u[:,0].max()),float(u[:,1].max())
    d["uw"]=max(d["umax"]-d["umin"],1e-6); d["vh"]=max(d["vmax"]-d["vmin"],1e-6)
tot=sum(d["uw"]*d["vh"] for d in info)
sg=math.sqrt((ATLAS*ATLAS*0.72)/tot)
for d in info:
    d["bw"]=max(1,int(math.ceil(d["uw"]*sg))); d["bh"]=max(1,int(math.ceil(d["vh"]*sg)))
    d["sx"]=d["bw"]/d["uw"]; d["sy"]=d["bh"]/d["vh"]
order=sorted(range(len(info)), key=lambda i:(-info[i]["bh"], info[i]["bw"]))
PAD=3;x=0;y=0;sh=0
for i in order:
    d=info[i]
    if x+d["bw"]+PAD>ATLAS: x=0;y+=sh+PAD;sh=0
    d["ox"]=x; d["oy"]=y
    x+=d["bw"]+PAD; sh=max(sh,d["bh"])

# build atlas exactly as before
atlas=np.zeros((ATLAS,ATLAS,3),dtype=np.float32)
for d in info:
    if os.path.exists(d["src"]):
        im=bpy.data.images.load(d["src"]); w,h=im.size
        px=np.empty(w*h*4,dtype=np.float32); im.pixels.foreach_get(px)
        src=px.reshape(h,w,4)[::-1]
        xs=(np.arange(d["bw"])+0.5)/d["sx"]+d["umin"]
        ys=(np.arange(d["bh"])+0.5)/d["sy"]+d["vmin"]
        sx=np.clip((xs*w).astype(np.int32),0,w-1); sy=np.clip((ys*h).astype(np.int32),0,h-1)
        atlas[d["oy"]:d["oy"]+d["bh"], d["ox"]:d["ox"]+d["bw"]]=src[np.ix_(sy,sx)][:,:,:3]
        bpy.data.images.remove(im)

print("ATLAS unique colors sample:", np.unique(atlas.reshape(-1,3)[::997],axis=0)[:5])

# now compare: for 3 parts, take original UV -> expected atlas pixel, and check new UV -> same
import random
random.seed(0)
for d in random.sample(info,3):
    u=d["uv"]
    # old sample in source
    im=bpy.data.images.load(d["src"]); w,h=im.size
    px=np.empty(w*h*4,dtype=np.float32); im.pixels.foreach_get(px)
    src=px.reshape(h,w,4)[::-1]
    idx=random.randrange(len(u))
    ou=u[idx]
    # expected atlas pixel
    ex=int(((ou[0]-d["umin"])*d["sx"]+d["ox"]))
    ey=int(((ou[1]-d["vmin"])*d["sy"]+d["oy"]))
    sx=int(np.clip((ou[0]*w).astype(int),0,w-1)); sy=int(np.clip((ou[1]*h).astype(int),0,h-1))
    exp=src[sy,sx,:3]
    got=atlas[min(ey,ATLAS-1),min(ex,ATLAS-1)]
    # new uv of that loop
    nu=(ou[0]-d["umin"])*d["sx"]+d["ox"]
    nv=1.0-((ou[1]-d["vmin"])*d["sy"]+d["oy"])/ATLAS
    print(d["obj"].name, "srcuv",ou.round(4), "atlaspx",(ex,ey), "exp",exp.round(3), "got",got.round(3),
          "newuv",(round(nu,2),round(nv,4)), "-> pixel", (int(nu), int((1-nv)*ATLAS)))
    bpy.data.images.remove(im)
print("DONE")
