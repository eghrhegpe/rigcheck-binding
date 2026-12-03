import bpy, sys, time, os
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import Counter

t0=time.time()
VX=float(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else 0.02
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"D:\GameDev\assets-3d-model\千恋万花-丛雨\绑定成品\congyu_textured.glb")
objs=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.name.startswith("Icosphere")]
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
bpy.ops.object.join()
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
ob=bpy.context.view_layer.objects.active; me=ob.data
me.calc_loop_triangles()
print("SRC vt",len(me.vertices),"tri",len(me.loop_triangles))
# 数洞
eu=Counter()
for p in me.polygons:
    vs=list(p.vertices)
    for i in range(len(vs)):
        a,b=sorted((vs[i],vs[(i+1)%len(vs)])); eu[(a,b)]+=1
boundary=sum(1 for c in eu.values() if c==1)
print("BEFORE boundary_edges",boundary)
# 补洞：把所有边界边围成的洞填平（fill_holes 需要 sdef + 选择边界）
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
# 先数选中边界
count=0
for e in me.edges:
    if e.select: count+=1
print("SELECTED boundary edges",count)
# 反复填直到没边界（fill_holes 一次填 sdef 个边以内的洞，循环）
for it in range(30):
    bpy.ops.mesh.fill_holes(sides=1000)
    bpy.ops.mesh.select_non_manifold()
    n=sum(1 for e in me.edges if e.select)
    if n==0: break
print("AFTER_FILL iterations",it+1,"remaining_boundary",n)
bpy.ops.object.mode_set(mode='OBJECT')
me=bpy.context.view_layer.objects.active.data
me.calc_loop_triangles()
print("PATCHED vt",len(me.vertices),"tri",len(me.loop_triangles))
# 体素化（射线奇偶 + 三轴投票）
co=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
tri_idx=np.zeros(len(me.loop_triangles)*3,dtype=np.int32); me.loop_triangles.foreach_get("vertices",tri_idx)
tris=tri_idx.reshape(-1,3)
bvh=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(t) for t in tris])
mn,mx=co.min(0),co.max(0)
N=np.ceil((mx-mn)/VX).astype(int)+1
print("GRID",N.tolist(),"cells",int(N.prod()))
filledX=np.zeros(N,dtype=bool); filledY=np.zeros(N,dtype=bool); filledZ=np.zeros(N,dtype=bool)
def cast(moving, target):
    per=[i for i in range(3) if i!=moving]
    for i_a in range(N[moving]):
        for i_b in range(N[per[0]]):
            for i_c in range(N[per[1]]):
                o=Vector([0.0,0.0,0.0]); o[moving]=mn[moving]-VX*5
                o[per[0]]=mn[per[0]]+(i_b+0.5)*VX-0.0001*VX
                o[per[1]]=mn[per[1]]+(i_c+0.5)*VX+0.0001*VX
                dvec=[0.0,0.0,0.0]; dvec[moving]=1.0
                crossings=[]
                while True:
                    h=bvh.ray_cast(o,Vector(dvec))
                    if h[0] is None: break
                    crossings.append(h[0][moving])
                    o=h[0]+Vector(dvec)*(VX*0.0005)
                    if len(crossings)>2000: break
                for k in range(0,len(crossings)-1,2):
                    start,end=crossings[k],crossings[k+1]
                    s_i=int(np.ceil((start-mn[moving])/VX-0.5))
                    e_i=int(np.floor((end-mn[moving])/VX-0.5))
                    for i in range(max(0,s_i),min(N[moving],e_i+1)):
                        idx=[0,0,0]; idx[moving]=i; idx[per[0]]=i_b; idx[per[1]]=i_c
                        target[tuple(idx)]=True
cast(0,filledX); cast(1,filledY); cast(2,filledZ)
filled=(filledX.astype(int)+filledY.astype(int)+filledZ.astype(int))>=2
print("FILLED",int(filled.sum()),"X",int(filledX.sum()),"Y",int(filledY.sum()),"Z",int(filledZ.sum()))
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
out=os.path.join(r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\voxel","congyu_vxfill_%03d.glb"%int(VX*1000))
bpy.ops.object.select_all(action='DESELECT'); vob.select_set(True); bpy.context.view_layer.objects.active=vob
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_apply=True,export_selected_objects=True)
print("WROTE",out,os.path.getsize(out)//1024,"KB")
print("T",round(time.time()-t0,1),"s")
