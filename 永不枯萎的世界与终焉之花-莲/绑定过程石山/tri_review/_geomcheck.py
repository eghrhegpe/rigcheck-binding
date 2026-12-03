import bpy, os, sys, json, bmesh
from collections import defaultdict
from mathutils import Vector

def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = argv()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(a[0]))
meshes = [o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
tot = dict(tris=0, boundary_edges=0, nonmanifold_edges=0, loose_verts=0, zero_area_faces=0)
comp_count=0; open_comps=0; flipped_comps=0; sizes=[]; uv_missing=0; uv_layers=set()
for ob in meshes:
    me = ob.data
    if not me.uv_layers: uv_missing += 1
    for u in me.uv_layers: uv_layers.add(u.name)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update(); bm.edges.index_update(); bm.faces.index_update()
    nv = len(bm.verts)
    tot["tris"] += len(bm.faces)
    tot["boundary_edges"] += sum(1 for e in bm.edges if len(e.link_faces)==1)
    tot["nonmanifold_edges"] += sum(1 for e in bm.edges if len(e.link_faces)>2)
    tot["loose_verts"] += sum(1 for v in bm.verts if not v.link_faces)
    tot["zero_area_faces"] += sum(1 for f in bm.faces if f.calc_area() < 1e-12)
    parent = list(range(nv))
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(x,y):
        a1=find(x); b1=find(y)
        if a1!=b1: parent[a1]=b1
    for f in bm.faces:
        vs=[v.index for v in f.verts]
        for i in range(1,len(vs)): union(vs[0],vs[i])
    comps=defaultdict(list); comp_of_edge={}
    for f in bm.faces:
        c=find(f.verts[0].index); comps[c].append(f)
    for f in bm.faces:
        c=find(f.verts[0].index)
        for e in f.edges: comp_of_edge[e.index]=c
    comp_count += len(comps)
    for c, fl in comps.items():
        pts=[v.co for f in fl for v in f.verts]
        if not pts: continue
        cen=Vector((sum(p.x for p in pts)/len(pts), sum(p.y for p in pts)/len(pts), sum(p.z for p in pts)/len(pts)))
        bedges=sum(1 for e in bm.edges if len(e.link_faces)==1 and comp_of_edge.get(e.index)==c)
        if bedges>0: open_comps+=1
        outward=0; inward=0
        for f in fl:
            cv=f.calc_center_median()-cen
            if cv.length<1e-9: continue
            if f.normal.dot(cv)>0: outward+=1
            else: inward+=1
        if inward>outward and inward>len(fl)*0.9: flipped_comps+=1
    sizes.append((len(bm.faces), ob.name))
    bm.free()
sizes.sort(reverse=True)
print("MESHES", len(meshes), "COMPONENTS", comp_count, "open_comps", open_comps, "flipped_comps", flipped_comps)
print("UV_MISSING_MESHES", uv_missing, "UV_LAYERS", sorted(uv_layers))
print("TOTAL", json.dumps(tot))
print("TOP10", json.dumps(sizes[:10]))
print("SMALL_LT20f", sum(1 for s,_ in sizes if s<20), "TINY_LT5f", sum(1 for s,_ in sizes if s<5))
