# -*- coding: utf-8 -*-
"""Triangle route: add the MISSING step -- whole-model UV re-layout (atlas), matching the quad route's uv-layout.png."""
import bpy, os, sys, math, json, collections
from mathutils import Vector

OUT = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
GLB = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

meshes=[o for o in bpy.data.objects if o.type=="MESH" and len(o.data.polygons)]
print("MESHES_IN", len(meshes))

bpy.ops.object.select_all(action="DESELECT")
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = "lian_tri"
print("JOINED verts", len(obj.data.vertices), "polys", len(obj.data.polygons), "matslots", len(obj.data.materials))

# keep the ORIGINAL per-part colors readable before we drop material slots
base_cols = {}
if obj.data.materials:
    for i, m in enumerate(obj.data.materials):
        try:
            base_cols[i] = list(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)
        except Exception:
            base_cols[i] = None
print("MATSLOT_COLORS", json.dumps(base_cols, ensure_ascii=False))

if obj.data.uv_layers: obj.data.uv_layers.remove(obj.data.uv_layers[0])
obj.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.002, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
print("SMART_UV_DONE", [u.name for u in obj.data.uv_layers])

me=obj.data
parent=list(range(len(me.loops)))
def find(x):
    while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
    return x
def uni(x,y):
    rx,ry=find(x),find(y)
    if rx!=ry: parent[rx]=ry
ec=collections.defaultdict(int)
for p in me.polygons:
    for k in range(p.loop_total):
        l=p.loop_start+k; l2=p.loop_start+(k+1)%p.loop_total
        ec[(min(l,l2),max(l,l2))]+=1
for (x,y),c in ec.items():
    if c>0: uni(x,y)
comp=collections.defaultdict(list)
for i in range(len(me.loops)): comp[find(i)].append(i)
print("UV_ISLANDS", len(comp))
sizes=sorted((len(v) for v in comp.values()), reverse=True)
print("TOP_ISLAND_SIZES", sizes[:12])

blend=os.path.join(OUT,"lian_tri_uv.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
print("SAVED_BLEND", blend)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.wm.obj_export(filepath=os.path.join(OUT,"lian_tri_uv.obj"),
    export_selected_objects=True, export_uv=True, export_materials=True,
    export_triangulated_mesh=True, path_mode="COPY", forward_axis="Y", up_axis="Z")
print("SAVED_OBJ")

bb=[obj.matrix_world @ Vector(c) for c in obj.bound_box]
mn=[round(min(v[i] for v in bb),4) for i in range(3)]
mx=[round(max(v[i] for v in bb),4) for i in range(3)]
print("WORLD_BBOX_MIN", mn)
print("WORLD_BBOX_MAX", mx)
print("DONE")
