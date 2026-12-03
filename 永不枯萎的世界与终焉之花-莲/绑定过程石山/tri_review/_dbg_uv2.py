# -*- coding: utf-8 -*-
"""Probe: after re-UV, what UV values does each object actually hold, and what does the
texture node sample? Render a UV-grid check."""
import bpy, os, math, sys
import numpy as np
from mathutils import Vector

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
    info.append(dict(obj=o,uv=uv,src=os.path.join(IMGD,o.name+".png"), nl=n))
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

print("=== BEFORE WRITE ===")
for d in info[:3]:
    print(d["obj"].name, "uv range", d["umin"], d["umax"], d["vmin"], d["vmax"], "loops", d["nl"], "uvlayer", d["obj"].data.uv_layers.active.name)

for d in info:
    u=d["uv"]
    nu=(u[:,0]-d["umin"])*d["sx"]+d["ox"]
    nv=1.0-(d["oy"]+(1.0-(u[:,1]-d["vmin"])/d["vh"])*d["bh"])/ATLAS
    arr=np.stack([nu,nv],1).astype(np.float32)
    d["obj"].data.uv_layers.active.data.foreach_set("uv", arr.ravel())
    d["obj"].data.update()

print("=== AFTER WRITE ===")
for d in info[:3]:
    uvl=d["obj"].data.uv_layers.active
    n=len(d["obj"].data.loops)
    chk=np.zeros((n,2),dtype=np.float32); uvl.data.foreach_get("uv",chk.ravel())
    print(d["obj"].name,"readback u",round(float(chk[:,0].min()),1),round(float(chk[:,0].max()),1),
          "v",round(float(chk[:,1].min()),4),round(float(chk[:,1].max()),4), "n",n,"vs",d["nl"])
    print("   uv_layers:", [(l.name, l==uvl) for l in d["obj"].data.uv_layers])
print("DONE")
