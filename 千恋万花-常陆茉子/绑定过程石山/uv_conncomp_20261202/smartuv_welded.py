"""Run Blender Smart UV Project on a welded OBJ and count UV islands (same corner-key DSU)."""
import bpy, sys, json
from pathlib import Path
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = argv[argv.index("--src") + 1]
out = argv[argv.index("--out") + 1]
sys.path.insert(0, r"D:\GameDev\assets-3d-model\_rigcheck")
import riglib
meshes, _, _ = riglib.import_model(src)
meshes = [o for o in meshes if o.type == "MESH"]
ob = meshes[0]
bpy.context.view_layer.objects.active = ob
for o in bpy.context.selected_objects: o.select_set(False)
ob.select_set(True)
uv = ob.data.uv_layers.new(name="smartuv_test")
ob.data.uv_layers.active = uv
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15192, island_margin=0.002)  # 66 deg
bpy.ops.object.mode_set(mode="OBJECT")
me = ob.data; layer = me.uv_layers.active; uvdata = layer.data
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a,b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
loops=[]
for p in me.polygons:
    ls=[p.loop_start+j for j in range(p.loop_total)]
    loops.extend(ls)
    for i in range(len(ls)): union(ls[i], ls[(i+1)%len(ls)])
km={}
for li in loops:
    vi=me.loops[li].vertex_index; u,v=uvdata[li].uv
    k=(vi, round(u,4), round(v,4))
    if k in km: union(km[k], li)
    else: km[k]=li
n=len({find(li) for li in loops})
Path(out).write_text(json.dumps({"src":src,"uv_islands":n,"faces":len(me.polygons),"verts":len(me.vertices)},ensure_ascii=False,indent=1),encoding="utf-8")
print("SMARTUV", n, "faces", len(me.polygons))
