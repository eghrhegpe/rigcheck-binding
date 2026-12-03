import bpy, sys, time, os
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import Counter

t0=time.time()
VX=float(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else 0.02
REMESH_VOXEL=VX*0.5   # remesh 体素尺寸=目标体素的一半，够水密
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"D:\GameDev\assets-3d-model\千恋万花-丛雨\绑定成品\congyu_textured.glb")
objs=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.name.startswith("Icosphere")]
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
bpy.ops.object.join()
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
ob=bpy.context.view_layer.objects.active
# Voxel Remesh：拓扑无关封口
md=ob.modifiers.new("VoxelRemesh",'REMESH')
md.mode='VOXEL'; md.voxel_size=REMESH_VOXEL; md.adaptivity=0.0
bpy.ops.object.modifier_apply(modifier=md.name)
me=ob.data; me.calc_loop_triangles()
eu=Counter()
for p in me.polygons:
    vs=list(p.vertices)
    for i in range(len(vs)):
        a,b=sorted((vs[i],vs[(i+1)%len(vs)])); eu[(a,b)]+=1
boundary=sum(1 for c in eu.values() if c==1)
print("REMESHEXIT vt",len(me.vertices),"tri",len(me.loop_triangles),"boundary",boundary)
# 体素化
co=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
tri_idx=np.zeros(len(me.loop_triangles)*3,dtype=np.int32); me.loop_triangles.foreach_get("vertices",tri_idx)
tris=tri_idx.reshape(-1,3)
bvh=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(t) for t in tris])
mn,mx=co.min(0),co.max(0)
N=np.ceil((mx-mn)/VX).astype(int)+1
print("GRID",N.tolist(),"cells",int(N.prod()))
filled=np.zeros(N,dtype=bool)
# 单轴（Z，垂直）射线填充；水密后奇偶即内外
for i_x in range(N[0]):
    for i_y in range(N[1]):
        o=Vector([mn[0]+(i_x+0.5)*VX-0.0001*VX, mn[1]+(i_y+0.5)*VX+0.0001*VX, mn[2]-VX*5])
        dvec=Vector([0,0,1])
        crossings=[]
        while True:
            h=bvh.ray_cast(o,dvec)
            if h[0] is None: break
            crossings.append(h[0].z)
            o=h[0]+dvec*(VX*0.0005)
            if len(crossings)>2000: break
        for k in range(0,len(crossings)-1,2):
            start,end=crossings[k],crossings[k+1]
            s_i=int(np.ceil((start-mn[2])/VX-0.5))
            e_i=int(np.floor((end-mn[2])/VX-0.5))
            for i in range(max(0,s_i),min(N[2],e_i+1)):
                filled[i_x,i_y,i]=True
print("FILLED",int(filled.sum()))
verts=[]; faces=[]; vt={}
def vid(p):
    k=vt.get(p)
    if k is None:
        k=len(verts); vt[p]=k
        verts.append((mn[0]+p[0]*VX,mn[1]+p[1]*VX,mn[2]+p[2]*VX))
    return k
DIRS=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
CORNERS=[(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
FQ=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
for x,y,z in map(tuple,np.argwhere(filled)):
    for d,fq in zip(DIRS,FQ):
        nb=(x+d[0],y+d[1],z+d[2])
        if 0<=nb[0]<N[0] and 0<=nb[1]<N[1] and 0<=nb[2]<N[2] and filled[nb]: continue
        faces.append([vid((x+C[0],y+C[1],z+C[2])) for C in [CORNERS[i] for i in fq]])
print("VERTS",len(verts),"FACES",len(faces))
nm=bpy.data.meshes.new("voxel"); nm.from_pydata(verts,[],faces)
vob=bpy.data.objects.new("voxel",nm); bpy.context.scene.collection.objects.link(vob)
mat=bpy.data.materials.new("voxel_mat"); mat.use_nodes=True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.81,0.88,0.79,1)
vob.data.materials.append(mat)
out=os.path.join(r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\voxel","congyu_vxremesh_%03d.glb"%int(VX*1000))
# 清场：只留体素对象（删掉 remesh 原身/骨架/贴图，避免混入 GLB）
for o in list(bpy.context.scene.objects):
    if o != vob:
        bpy.data.objects.remove(o, do_unlink=True)
for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures, bpy.data.actions):
    for x in list(blk):
        if x.users == 0:
            blk.remove(x)
bpy.ops.object.select_all(action='DESELECT'); vob.select_set(True); bpy.context.view_layer.objects.active=vob
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_apply=True)
print("WROTE",out,os.path.getsize(out)//1024,"KB")
print("T",round(time.time()-t0,1),"s")
