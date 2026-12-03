# -*- coding: utf-8 -*-
"""TRI ROUTE + MISSING STEP (UV repaint -> single unified atlas), corrected:
   keep each part's own UV -> pack all 103 parts into ONE 4096 atlas -> resample the
   103 per-part Tripo textures into it -> re-UV every part with NORMALISED atlas UVs
   -> one atlas material -> export GLB + render 3 views (same camera as the original).
   Coordinate convention: numpy row 0 = BOTTOM (Blender image order) for BOTH atlas and sources.
"""
import bpy, os, math, sys
import numpy as np
from mathutils import Vector

OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"
IMGD = os.path.join(OUT,"src_tex")
ATLAS= 4096
PAD  = 3
PNG  = os.path.join(OUT,"atlas_final.png")

def load_rgb(path):
    im=bpy.data.images.load(path)
    w,h=im.size
    px=np.empty(w*h*4,dtype=np.float32); im.pixels.foreach_get(px)
    arr=px.reshape(h,w,4).copy()          # row0 = BOTTOM
    bpy.data.images.remove(im)
    return arr

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
info=[]
for o in objs:
    uvl=o.data.uv_layers.active; n=len(o.data.loops)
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
x=0;y=0;sh=0
for i in order:
    d=info[i]
    if x+d["bw"]+PAD>ATLAS: x=0;y+=sh+PAD;sh=0
    d["ox"]=x; d["oy"]=y
    x+=d["bw"]+PAD; sh=max(sh,d["bh"])
print("ATLAS_USED",y+sh,"of",ATLAS)

atlas=np.zeros((ATLAS,ATLAS,4),dtype=np.float32)
for d in info:
    if not os.path.exists(d["src"]): continue
    src=load_rgb(d["src"]); h,w,_=src.shape
    xs=(np.arange(d["bw"])+0.5)/d["sx"]+d["umin"]
    ys=(np.arange(d["bh"])+0.5)/d["sy"]+d["vmin"]
    sx=np.clip((xs*w).astype(np.int32),0,w-1)
    sy=np.clip((ys*h).astype(np.int32),0,h-1)
    atlas[d["oy"]:d["oy"]+d["bh"], d["ox"]:d["ox"]+d["bw"], :3]=src[np.ix_(sy,sx)][:,:,:3]
atlas[:,:,3]=1.0
tmp=bpy.data.images.new("tmp_atlas",ATLAS,ATLAS,alpha=False)
tmp.pixels.foreach_set(atlas.ravel())
tmp.filepath_raw=PNG; tmp.file_format="PNG"; tmp.save()
bpy.data.images.remove(tmp)
print("SAVED atlas_final.png")

# ---- NORMALISED re-UV (row0 = bottom) ----
for d in info:
    u=d["uv"]
    nu=((u[:,0]-d["umin"])*d["sx"]+d["ox"])/ATLAS
    nv=(d["oy"]+(u[:,1]-d["vmin"])/d["vh"]*d["bh"])/ATLAS
    d["obj"].data.uv_layers.active.data.foreach_set("uv", np.stack([nu,nv],1).astype(np.float32).ravel())
    d["obj"].data.update()
chk=np.zeros((len(info[0]["obj"].data.loops),2),dtype=np.float32)
info[0]["obj"].data.uv_layers.active.data.foreach_get("uv",chk.ravel())
print("READBACK u",round(float(chk[:,0].min()),5),round(float(chk[:,0].max()),5),
      "v",round(float(chk[:,1].min()),5),round(float(chk[:,1].max()),5))
allmin=1;allmax=0
for d in info:
    c=np.zeros((len(d["obj"].data.loops),2),dtype=np.float32)
    d["obj"].data.uv_layers.active.data.foreach_get("uv",c.ravel())
    allmin=min(allmin,float(c.min())); allmax=max(allmax,float(c.max()))
print("GLOBAL_UV_RANGE",round(allmin,5),round(allmax,5))

aimg=bpy.data.images.load(PNG); aimg.colorspace_settings.name="sRGB"
print("IMG",aimg.source,aimg.size[:])
mat=bpy.data.materials.new("atlas_mat"); mat.use_nodes=True
nt=mat.node_tree; bsdf=nt.nodes["Principled BSDF"]
tex=nt.nodes.new("ShaderNodeTexImage"); tex.image=aimg; tex.location=(-400,0); tex.extension="EXTEND"
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Metallic"].default_value=0.0; bsdf.inputs["Roughness"].default_value=0.9
for o in objs:
    o.data.materials.clear(); o.data.materials.append(mat)
print("MATERIAL_ASSIGNED")

scn=bpy.context.scene
try: scn.render.engine="BLENDER_EEVEE_NEXT"
except Exception: scn.render.engine="BLENDER_EEVEE"
scn.render.resolution_x=640; scn.render.resolution_y=900
w=bpy.data.worlds.new("W"); scn.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.30,0.32,0.38,1)
sun=bpy.data.objects.new("Sun",bpy.data.lights.new("Sun","SUN")); scn.collection.objects.link(sun)
sun.data.energy=3.5; sun.rotation_euler=(math.radians(75),0,math.radians(35))
cd=bpy.data.cameras.new("C"); cam=bpy.data.objects.new("C",cd); scn.collection.objects.link(cam)
scn.camera=cam
bb=[o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
ctr=Vector(((mn[0]+mx[0])/2,(mn[1]+mx[1])/2,(mn[2]+mx[2])/2))
d=1.9
for nm,loc in {"front":(ctr.x+d,ctr.y,ctr.z),"threeq":(ctr.x+d*0.7,ctr.y+d*0.72,ctr.z),"side":(ctr.x,ctr.y+d,ctr.z)}.items():
    cam.location=Vector(loc)
    cam.rotation_euler=(Vector(ctr)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=os.path.join(OUT,"A_atlas_"+nm+".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED",nm)

bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"lian_tri_atlas.glb"), export_format="GLB",
                          export_materials="EXPORT", export_image_format="AUTO")
print("SAVED_GLB", os.path.getsize(os.path.join(OUT,"lian_tri_atlas.glb")))
print("DONE")
