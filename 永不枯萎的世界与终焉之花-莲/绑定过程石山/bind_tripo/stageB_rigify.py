"""莲 stageB: stageA → 删 face 子树 → rigify generate → heat → snap → ≤4 影响 → deform GLB
   复用茉子 rig_v4/stageB_rigify.py 纪律; 莲网格名 LianBody, metarig 名 Metarig"""
import bpy, sys, bmesh
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
BLEND_IN, GLB_OUT, BLEND_OUT = (argv[argv.index("--blend")+1], argv[argv.index("--glb")+1], argv[argv.index("--save")+1])
bpy.ops.wm.open_mainfile(filepath=BLEND_IN)
import addon_utils
addon_utils.enable("rigify", default_set=True, persistent=True)
mesh = bpy.data.objects["Body"]; mesh.name = "LianBody"
meta = bpy.data.objects["Metarig"]

# 0) 删 face 子树 (表情走贴图/morph; 丛雨对照 noface −49%)
bpy.context.view_layer.objects.active = meta
bpy.ops.object.mode_set(mode='EDIT')
mb = meta.data
face_bones = [b.name for b in mb.edit_bones if b.name == "face" or b.name.startswith("face.")]
for nm in face_bones:
    eb = mb.edit_bones.get(nm)
    if eb: mb.edit_bones.remove(eb)
bpy.ops.object.mode_set(mode='OBJECT')
print(f"[face] removed {len(face_bones)} face bones")

# 1) 清理退化几何
bm = bmesh.new(); bm.from_mesh(mesh.data)
bad_f = [f for f in bm.faces if f.calc_area() < 1e-10]
bmesh.ops.delete(bm, geom=bad_f, context="FACES")
bad_e = [e for e in bm.edges if e.is_valid and e.calc_length() < 1e-7]
bmesh.ops.delete(bm, geom=bad_e, context="EDGES_FACES")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
loose = [v for v in bm.verts if not v.link_faces and not v.link_edges]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.to_mesh(mesh.data); bm.free(); mesh.data.update()
print(f"[clean] zero-area={len(bad_f)} zero-len={len(bad_e)} loose={len(loose)} verts={len(mesh.data.vertices)} polys={len(mesh.data.polygons)}")

# 2) rigify generate
bpy.ops.object.select_all(action="DESELECT")
meta.select_set(True); bpy.context.view_layer.objects.active = meta
bpy.ops.pose.rigify_generate()
rig = bpy.context.active_object; rig.name = "Lian_Rig"
deform = [b.name for b in rig.data.bones if b.use_deform]
print(f"[generate] bones={len(rig.data.bones)} deform={len(deform)}")

# 3) heat
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
vg_idx = {g.index for g in mesh.vertex_groups}
covered = sum(1 for v in mesh.data.vertices if any(gr.weight > 0 for gr in v.groups if gr.group in vg_idx))
print(f"[heat] covered {covered}/{len(mesh.data.vertices)}")

# 3b) 零权重 → 最近形变骨吸附
def seg_dist(p, a, b):
    ab = b - a; L2 = ab.length_squared
    if L2 < 1e-12: return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / L2))
    return (p - (a + ab * t)).length
to_arm = rig.matrix_world.inverted() @ mesh.matrix_world
BONES = {b.name: (b.head_local, b.tail_local) for b in rig.data.bones if b.use_deform and b.name in mesh.vertex_groups}
gmap = {g.name: g for g in mesh.vertex_groups}
n_snap = 0
for v in mesh.data.vertices:
    if any(gr.weight > 0 for gr in v.groups if gr.group in vg_idx): continue
    p = to_arm @ v.co
    name, dist = min(((nm, seg_dist(p, h, t)) for nm, (h, t) in BONES.items()), key=lambda x: x[1])
    gmap[name].add([v.index], 1.0, "REPLACE"); n_snap += 1
    if dist > 0.05: print(f"[snap] FAR {name} d={dist:.3f}")
print(f"[snap] {n_snap} snapped")
mesh.data.update()

# 4) ≤4 影响 (active 必须是网格, 否则 mode_set WEIGHT_PAINT 报 enum not found)
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
bpy.ops.object.vertex_group_limit_total(limit=4)
bpy.ops.object.mode_set(mode="OBJECT")

# 5) deform-only GLB
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB", use_selection=True,
                          export_def_bones=True, export_apply=False, export_animations=False,
                          export_skins=True, export_yup=True)
print(f"[export] {GLB_OUT}")
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print("[stageB] saved")
