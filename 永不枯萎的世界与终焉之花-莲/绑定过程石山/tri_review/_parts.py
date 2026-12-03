import bpy, os, sys, json, bmesh
from collections import defaultdict
from mathutils import Vector

def argv():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a = argv()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(a[0]))
meshes = [o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
rows = []
for ob in meshes:
    me = ob.data
    bb = [tuple(round(c,4) for c in v) for v in ob.bound_box]
    xs=[v[0] for v in bb]; ys=[v[1] for v in bb]; zs=[v[2] for v in bb]
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.edges.index_update()
    tri = len(bm.faces)
    bedges = sum(1 for e in bm.edges if len(e.link_faces)==1)
    # uv islands
    uvl = me.uv_layers.active
    islands = 0
    if uvl:
        seen=set(); adj=defaultdict(set)
        for p in me.polygons:
            vs=list(p.vertices)
            for i in range(len(vs)):
                a1=vs[i]; b1=vs[(i+1)%len(vs)]
                adj[a1].add(b1); adj[b1].add(a1)
        for p in me.polygons:
            root=p.vertices[0]
            if root in seen: continue
            stack=[root]; islands+=1
            while stack:
                x=stack.pop()
                if x in seen: continue
                seen.add(x)
                for y in adj[x]:
                    if y not in seen: stack.append(y)
    bm.free()
    rows.append(dict(name=ob.name, mat=(ob.data.materials[0].name if ob.data.materials else None),
        tri=tri, bedges=bedges, islands=islands,
        lo=[round(min(xs),4),round(min(ys),4),round(min(zs),4)],
        hi=[round(max(xs),4),round(max(ys),4),round(max(zs),4)]))
print("JSON_START")
print(json.dumps(rows, ensure_ascii=False))
print("JSON_END")
