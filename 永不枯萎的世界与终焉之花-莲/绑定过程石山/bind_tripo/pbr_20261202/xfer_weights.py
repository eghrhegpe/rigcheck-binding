"""莲 常服主线 PBR 新网格 ← 旧 stageB 搬权重（KDTree 最近点 + 按组 foreach_set）。

背景：新权威源 `莲-水手服-v1-2kpbr` 焊后 25,018 顶点，旧 `lian_stageB.blend` 的 LianBody 25,011
（Δ7），外框逐维相同 → 按「骨架是负担、权重才是值」（AGENTS 死路表）走搬权重，不重跑绑骨链。

做的事：
  1. 开旧 stageB（Lian_Rig 501 骨 + LianBody 73 顶点组 + Metarig 158 骨）
  2. 导入新焊件，逐顶点找旧网格最近点继承权重（按**名字**建组，不靠索引；>10mm 记 uncovered）
  3. 换 mesh：新件接上原 armature 修改器与父级，旧件移出场景
  4. 出 GLB（只导 deform 骨）+ 存 blend，供 glb_probe --poses 复验

用法（cwd 主仓根）：
    blender -b --factory-startup --python <本文件> -- --old <stageB.blend> --new <焊后.obj> \
        --glb <出 GLB> --save <出 blend>
"""
import bpy, sys
from mathutils import kdtree

argv = sys.argv[sys.argv.index("--") + 1:]
def flag(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

OLD, NEW = flag("--old"), flag("--new")
GLB, SAVE = flag("--glb"), flag("--save")
MAXDIST = 0.010  # 米：最近点超过 10mm 视为没搬到

bpy.ops.wm.open_mainfile(filepath=OLD)
old = bpy.data.objects["LianBody"]
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.endswith("_Rig"))

bpy.ops.wm.obj_import(filepath=NEW)
new = bpy.context.active_object
new.name = "LianBodyPBR"

src, tgt = old.data, new.data
src_g, tgt_g = old.vertex_groups, new.vertex_groups

kt = kdtree.KDTree(len(src.vertices))
for i, v in enumerate(src.vertices):
    kt.insert(v.co, i)
kt.balance()

# 生成端件与旧 stageB 件之间可能差一个绕 Z 的 90° 族旋转（实测新件 X/Y 跨度与旧件互换）。
# 不靠目视定轴：四个候选各试一次，取命中顶点最多的那个（AGENTS「朝向别靠眼睛」）。
from mathutils import Matrix
cands = {'0': Matrix.Identity(3).to_4x4(),
         'Z90': Matrix.Rotation(1.5707963, 4, 'Z'),
         'Z180': Matrix.Rotation(3.1415926, 4, 'Z'),
         'Z-90': Matrix.Rotation(-1.5707963, 4, 'Z')}
best, best_hit, best_mat = None, -1, None
for tag, rot in cands.items():
    hit = 0
    for v in tgt.vertices:
        _co, idx, dist = kt.find(rot @ (new.matrix_world @ v.co))
        if dist <= MAXDIST:
            hit += 1
    print("PICK|%s matched=%d/%d" % (tag, hit, len(tgt.vertices)))
    if hit > best_hit:
        best, best_hit, best_mat = tag, hit, rot
print("PICK|winner=%s matched=%d" % (best, best_hit))

# 把胜出旋转烘进新件局部系
for v in tgt.vertices:
    v.co = best_mat.to_3x3() @ (new.matrix_world.to_3x3() @ v.co)
new.matrix_world = old.matrix_world
tgt.update()

to_old = old.matrix_world.inverted() @ new.matrix_world   # 新件顶点 → 旧件局部空间

old_gname = [g.name for g in src_g]
by_group = {n: [] for n in old_gname}          # 组名 → [(新顶点号, 权重)]
moved = uncovered = 0
for v in tgt.vertices:
    _co, idx, dist = kt.find(to_old @ v.co)
    if dist > MAXDIST:
        uncovered += 1
        continue
    moved += 1
    for ge in src.vertices[idx].groups:        # (group_index, weight)，按名字搬
        if ge.weight > 0:
            by_group[old_gname[ge.group]].append((v.index, ge.weight))

for name, pairs in by_group.items():
    if not pairs:
        continue
    vg = tgt_g.get(name) or tgt_g.new(name=name)
    buckets = {}                       # 同权值的顶点合并成一次 add，避免 25k×组 次调用
    for vid, w in pairs:
        buckets.setdefault(round(w, 4), []).append(vid)
    for w, vids in buckets.items():
        vg.add(vids, w, 'ADD')

tgt.update()
print("XFER|old_verts=%d new_verts=%d moved=%d uncovered=%d groups=%d" % (
    len(src.vertices), len(tgt.vertices), moved, uncovered, len(tgt_g)))

# 归一化：搬来的权重按顶点求和后可能不为 1
bpy.context.view_layer.objects.active = new
bpy.ops.object.select_all(action='DESELECT')
new.select_set(True)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)

# 换绑：新件接原修改器与父级
for m in list(old.modifiers):
    if m.type == 'ARMATURE':
        t = new.modifiers.new(m.name, 'ARMATURE')
        t.object = m.object
new.parent = old.parent
new.matrix_parent_inverse = old.matrix_parent_inverse.copy()
new.location, new.rotation_euler, new.scale = old.location, old.rotation_euler, old.scale
bpy.data.objects.remove(old, do_unlink=True)

bpy.ops.object.select_all(action='DESELECT')
new.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig

if GLB:
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=True,
                              export_skins=True, export_yup=True, export_animations=False,
                              export_def_bones=True)
    print("XFER|glb", GLB)
if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=SAVE)
    print("XFER|blend", SAVE)
