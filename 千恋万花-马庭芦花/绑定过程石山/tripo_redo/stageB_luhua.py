"""stageB_rigify.py — stageA.blend → rigify 生成 → 骨热绑定 → ≤4 骨/顶点 → deform-only GLB

纪律（docs/matsuri_rigify_trial_2026-11-27.md + luhua_rig_2026-11-28.md）：
  - 骨热前先删零面积面/零长度边（8 个零面就能让全部顶点拿不到权重）；
  - 形变数字只在 GLB 上量（下一步 glb_probe --poses），.blend 里 DEF-* 会被
    COPY_TRANSFORMS 挡住；
  - 导出仅 deform 骨 + 每顶点 ≤4 影响。

跑法（cwd = 资产根）：
  blender -b --factory-startup -P 千恋万花-常陆茉子\\.work\\rig_v4\\stageB_rigify.py -- \
      --blend <stageA.blend> --glb <out.glb> --save <out.blend>
"""
import bpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND_IN = argv[argv.index("--blend") + 1]
GLB_OUT = argv[argv.index("--glb") + 1]
BLEND_OUT = argv[argv.index("--save") + 1]

bpy.ops.wm.open_mainfile(filepath=BLEND_IN)
import addon_utils
addon_utils.enable("rigify", default_set=True, persistent=True)

mesh = bpy.data.objects["Body"]
meta = bpy.data.objects["Metarig"]

# ---------- 1. 清理退化几何：只删零面积面/零长度边/松散点，不动四边面拓扑 ----------
import bmesh
bm = bmesh.new()
bm.from_mesh(mesh.data)
bad_f = [f for f in bm.faces if f.calc_area() < 1e-10]
bmesh.ops.delete(bm, geom=bad_f, context="FACES")
bad_e = [e for e in bm.edges if e.is_valid and e.calc_length() < 1e-7]
bmesh.ops.delete(bm, geom=bad_e, context="EDGES_FACES")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
loose = [v for v in bm.verts if not v.link_faces and not v.link_edges]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.to_mesh(mesh.data)
bm.free()
mesh.data.update()
print(f"[clean] dropped {len(bad_f)} zero-area faces, {len(bad_e)} zero-len edges, "
      f"{len(loose)} loose verts")
print(f"[clean] verts={len(mesh.data.vertices)} polys={len(mesh.data.polygons)}")
bm = bmesh.new(); bm.from_mesh(mesh.data)
zero = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
bm.free()
print(f"[clean] zero-area faces remaining: {zero}")

# ---------- 2. rigify generate ----------
bpy.ops.object.select_all(action="DESELECT")
meta.select_set(True)
bpy.context.view_layer.objects.active = meta
bpy.ops.pose.rigify_generate()
rig = bpy.context.active_object
rig.name = "Matsuri_Rig"
print(f"[generate] rig={rig.name} bones={len(rig.data.bones)}")
deform = [b.name for b in rig.data.bones if b.use_deform]
print(f"[generate] deform bones={len(deform)}")

# ---------- 3. 骨热绑定 ----------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
print(f"[heat] groups={len(mesh.vertex_groups)}")
# 权重覆盖率
vg_idx = {g.index for g in mesh.vertex_groups}
covered = sum(1 for v in mesh.data.vertices
              if any(gr.weight > 0 for gr in v.groups if gr.group in vg_idx))
print(f"[heat] covered {covered}/{len(mesh.data.vertices)} verts")

# ---------- 3b. 零权重顶点 → 最近形变骨吸附 ----------
# 眼球/牙齿/舌等封闭壳 heat 给不了权重（heat 沿表面扩散，封闭壳与外壳不连通）。
# 实测 787 个：z[0.8,0.9] 头部内壳 709 + 脚底 16 + 胸侧 62。
from mathutils import Vector
def seg_dist(p, a, b):
    ab = b - a
    L2 = ab.length_squared
    if L2 < 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / L2))
    return (p - (a + ab * t)).length
to_arm = rig.matrix_world.inverted() @ mesh.matrix_world
BONES = {b.name: (b.head_local, b.tail_local) for b in rig.data.bones
         if b.use_deform and b.name in mesh.vertex_groups}
gmap = {g.name: g for g in mesh.vertex_groups}
n_snap = 0
for v in mesh.data.vertices:
    if any(gr.weight > 0 for gr in v.groups if gr.group in vg_idx):
        continue
    p = to_arm @ v.co
    name, dist = min(((nm, seg_dist(p, h, t)) for nm, (h, t) in BONES.items()),
                     key=lambda x: x[1])
    gmap[name].add([v.index], 1.0, "REPLACE")
    n_snap += 1
    if dist > 0.05:
        print(f"[snap] FAR {name} d={dist:.3f} at ({p.x:+.3f},{p.y:+.3f},{p.z:+.3f})")
print(f"[snap] {n_snap} verts snapped to nearest deform bone")
mesh.data.update()

# ---------- 4. 每顶点 ≤4 影响 ----------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
bpy.context.view_layer.objects.active = mesh
bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
bpy.ops.object.vertex_group_limit_total(limit=4)
bpy.ops.object.mode_set(mode="OBJECT")
print("[weights] limited to 4 influences/vertex")

# ---------- 5. 导出 deform-only GLB ----------
# use_selection 必须带：只选 rig+mesh，否则 metarig 会被导成第二个 skin
# （v4 首版实测 319 joints = 160+159，Unity 256 上限 WARN 就是这么来的）
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB",
                          use_selection=True,
                          export_def_bones=True,
                          export_apply=False, export_animations=False,
                          export_skins=True, export_yup=True)
print(f"[export] glb -> {GLB_OUT}")

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print(f"[stageB] saved {BLEND_OUT}")
