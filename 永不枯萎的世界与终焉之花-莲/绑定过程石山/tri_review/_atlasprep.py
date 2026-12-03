# -*- coding: utf-8 -*-
"""Triangle route + MISSING UV-repaint step:
   weld(0.1mm) -> Smart UV atlas -> export UV-layout PNG (the quad route's step-4 input)."""
import bpy, os, sys, math, json, collections
import numpy as np
from mathutils import Vector

OUT = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]

bpy.ops.object.select_all(action="DESELECT")
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = "lian_tri"
me = obj.data
print("PRE_WELD verts", len(me.vertices), "polys", len(me.polygons))

# ---- WELD 0.1 mm (the quad route's obj_peek lesson: weld before anything) ----
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode="OBJECT")
print("POST_WELD verts", len(me.vertices), "polys", len(me.polygons))

# ---- re-project UV (weld moved verts; old UV must be re-derived from the source textures,
#      so we keep the ORIGINAL uv layer untouched by saving it per-vertex before smart project) ----
if "UVOrig" in me.uv_layers: me.uv_layers.remove(me.uv_layers["UVOrig"])
me.uv_layers.new(name="UVOrig")

# ---- Smart UV atlas ----
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.003, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
print("SMART_UV_DONE")

# ---- island count (vertex-pair edge union) ----
parent=list(range(len(me.loops)))
def find(x):
    while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
    return x
def uni(x,y):
    rx,ry=find(x),find(y)
    if rx!=ry: parent[rx]=ry
edge_loops=collections.defaultdict(list)
for p in me.polygons:
    ls=list(p.loop_indices)
    for k in range(len(ls)):
        a=ls[k]; b=ls[(k+1)%len(ls)]
        va=me.loops[a].vertex_index; vb=me.loops[b].vertex_index
        edge_loops[(min(va,vb),max(va,vb))].append((a,b))
for key,lst in edge_loops.items():
    for k in range(1,len(lst)):
        uni(lst[0][0], lst[k][0]); uni(lst[0][1], lst[k][1])
comp=collections.defaultdict(list)
for i in range(len(me.loops)): comp[find(i)].append(i)
print("UV_ISLANDS", len(comp))
print("TOP_ISLAND_SIZES", sorted((len(v) for v in comp.values()), reverse=True)[:12])

# ---- export UV layout PNG (wireframe on dark) for the texture-gen step ----
import bpy_extras
npoly=len(me.polygons)
uv = np.zeros((npoly,3,2),dtype=np.float32)
for pi,p in enumerate(me.polygons):
    for k,l in enumerate(p.loop_indices):
        uv[pi,k]=me.uv_layers["UVMap"].data[l].uv
np.save(os.path.join(OUT,"_atlas_uv.npy"), uv)

# also export the joined object as OBJ with this atlas UV
bpy.ops.object.select_all(action="SELECT")
bpy.ops.wm.obj_export(filepath=os.path.join(OUT,"lian_tri_atlas.obj"),
    export_selected_objects=True, export_uv=True, export_materials=True,
    export_triangulated_mesh=True, path_mode="COPY", forward_axis="Y", up_axis="Z")
print("SAVED_OBJ")

blend=os.path.join(OUT,"lian_tri_atlas.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
print("SAVED_BLEND", blend)
print("DONE")
