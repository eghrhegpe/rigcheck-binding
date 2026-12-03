"""马庭芦花 阶段B: 载入 stageA.blend → ARMATURE_AUTO(heat) → rigify_generate → DEF 改名 → 导出 GLB.
用法: blender -b -P rig_luhua_stageB.py -- <stageA.blend> <outdir>
产出: luhua_rigged_v1.blend/.glb, rigging_report_v1.json
"""
import bpy, json, os, sys, math

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUTDIR = argv[0], argv[1]
BLEND = os.path.join(OUTDIR, "luhua_rigged_v1.blend")
GLB = os.path.join(OUTDIR, "luhua_rigged_v1.glb")
REPORT = os.path.join(OUTDIR, "rigging_report_v1.json")
log = {"variant": "v4 + metarig逐骨摆位(袖口角) + AUTO heat + generate"}
def step(name, **kw):
    log[name] = kw
    print(f"[LB] {name}: {json.dumps(kw, ensure_ascii=False)}", flush=True)

bpy.ops.wm.open_mainfile(filepath=SRC)
bpy.ops.preferences.addon_enable(module='rigify')
mesh = next(o for o in bpy.data.objects if o.type == 'MESH')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
arm.name = "Luhua_Rig_V1"

# heat: 骨热自动权重
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO', keep_transform=True)
zero = sum(1 for v in mesh.data.vertices if not any(g.weight > 0.001 for g in v.groups))
step("heat", zero_weight_verts=zero, verts=len(mesh.data.vertices))

# rigify generate
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object
n_def = sum(1 for b in rig.data.bones if b.use_deform and b.name.startswith("DEF-"))
step("generate", rig=rig.name, bones=len(rig.data.bones), def_bones=n_def)

# 顶点组名 metarig名 → DEF-名 对齐 (heat 权重落在 metarig 名的组上)
bone_map = {}
for b in rig.data.bones:
    if b.use_deform and b.name.startswith("DEF-"):
        bone_map.setdefault(b.name[4:], b.name)
renamed = 0
for vg in list(mesh.vertex_groups.keys()):
    if vg in bone_map and vg != bone_map[vg]:
        mesh.vertex_groups[vg].name = bone_map[vg]
        renamed += 1
mesh.parent = rig
for m in mesh.modifiers:
    if m.type == 'ARMATURE':
        m.object = rig

# 删除残留 metarig 对象 (257骨), 否则下游 check_bind/manifest 会选错骨架
meta = bpy.data.objects.get("Luhua_Rig_V1")
if meta and meta != rig:
    bpy.data.objects.remove(meta, do_unlink=True)
    step("drop_metarig", ok=True)

# 孤儿顶点组: heat 挂到 metarig 骨名但生成骨架无对应 DEF 骨 → GLB neutral_bone
bnames = {b.name for b in rig.data.bones}
orphans = [g.name for g in mesh.vertex_groups if g.name not in bnames]
step("orphan_vgs", names=orphans)
for name in orphans:
    tgt = "DEF-spine.005"  # 头/发根兜底
    g_src = mesh.vertex_groups.get(name)
    g_tgt = mesh.vertex_groups.get(tgt) or mesh.vertex_groups.new(name=tgt)
    idx_src, idx_tgt = g_src.index, g_tgt.index
    for v in mesh.data.vertices:
        for gg in v.groups:
            if gg.group == idx_src and gg.weight > 0.001:
                g_tgt.add([v.index], gg.weight, 'ADD')
    mesh.vertex_groups.remove(g_src)

# 零权重顶点按最近 DEF 骨配重 (check_bind 判 no-weights / 导出器 neutral_bone 的来源)
import numpy as _np2
_vco = _np2.array([[v.co.x, v.co.y, v.co.z] for v in mesh.data.vertices])
_wsum = _np2.zeros(len(mesh.data.vertices))
for g in mesh.vertex_groups:
    for v in mesh.data.vertices:
        pass  # 慢, 改用 foreach
_warr = _np2.zeros(len(mesh.data.vertices))
_vg_idx = {}
for g in mesh.vertex_groups:
    _vg_idx[g.index] = g.name
_wsum = _np2.zeros(len(mesh.data.vertices))
for v in mesh.data.vertices:
    s = 0.0
    for gg in v.groups:
        if gg.group in _vg_idx:
            s += gg.weight
    _wsum[v.index] = s
zero_vi = _np2.where(_wsum <= 0.001)[0]
bones_def = [b for b in rig.data.bones if b.use_deform and b.name.startswith("DEF-")]
bh = _np2.array([b.head_local for b in bones_def])
if len(zero_vi) and len(bh):
    gmap = {}
    for i, b in enumerate(bones_def):
        g = mesh.vertex_groups.get(b.name) or mesh.vertex_groups.new(name=b.name)
        gmap[i] = g
    for vi in zero_vi:
        j = int(_np2.argmin(_np2.linalg.norm(bh - _vco[vi], axis=1)))
        gmap[j].add([int(vi)], 1.0, 'REPLACE')
step("zero_fill", n=int(len(zero_vi)))

# 删零权重 DEF 骨及其顶点组 (JOINT_PALETTE: 259>256; 空骨在引擎里无用)
wcount = {}
for g in mesh.vertex_groups:
    wcount[g.name] = sum(1 for v in mesh.data.vertices
                         for gg in v.groups if gg.group == g.index and gg.weight > 0.001)
drop = [b.name for b in rig.data.bones
        if b.use_deform and wcount.get(b.name, 0) == 0]
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
# 保护有权重骨的祖先链 (删父骨会把裙/发链变成根关节, 转头时马尾不跟)
parent_of = {b.name: b.parent.name if b.parent else None for b in rig.data.edit_bones}
def ancestors(n):
    out = []
    while n and n in parent_of:
        n = parent_of[n]
        if n:
            out.append(n)
    return out
keep_anc = set()
for b in rig.data.bones:
    if b.use_deform and wcount.get(b.name, 0) > 0:
        keep_anc.update(ancestors(b.name))
drop = [n for n in drop if n not in keep_anc]
for n in drop:
    eb = rig.data.edit_bones.get(n)
    if eb:
        rig.data.edit_bones.remove(eb)
bpy.ops.object.mode_set(mode='OBJECT')
for n in drop:
    g = mesh.vertex_groups.get(n)
    if g:
        mesh.vertex_groups.remove(g)
step("drop_empty_bones", n=len(drop))
counts = [sum(1 for g in v.groups if g.weight > 0.001) for v in mesh.data.vertices]
step("def_rename", renamed=renamed, zero=counts.count(0),
     over4=sum(1 for c in counts if c > 4), max_infl=max(counts))

# 二级骨链(raw_copy, 骨名不带 DEF-)改为 DEF- 前缀: export_def_bones 按名过滤,
# 不改会被丢(权重落 neutral_bone); 改了才和 DEF-* 一起保留, 且不带 ORG-/MCH- 控制骨
n_chain = 0
for b in list(rig.data.bones):
    if b.name.startswith(("skirt_", "hair_I", "sleeve_")) and not b.name.startswith("DEF-"):
        old = b.name
        rig.data.bones[old].name = "DEF-" + old
        rig.data.bones["DEF-" + old].use_deform = True  # raw_copy 不继承 deform 标志
        if old in mesh.vertex_groups:
            mesh.vertex_groups[old].name = "DEF-" + old
        n_chain += 1
step("chain_def_rename", n=n_chain)

# 链骨父骨是 ORG-* (非形变) 会被 export_def_bones 过滤 → GLB 里链骨变根关节, 转头马尾不跟
# 改挂到对应的 DEF-* 骨
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
n_rep = 0
for b in rig.data.edit_bones:
    if b.name.startswith(("DEF-skirt_", "DEF-hair_I", "DEF-sleeve_")) and b.parent \
            and b.parent.name.startswith("ORG-"):
        d = rig.data.edit_bones.get(b.parent.name.replace("ORG-", "DEF-", 1))
        if d:
            b.parent = d
            n_rep += 1
bpy.ops.object.mode_set(mode='OBJECT')
step("chain_reparent", n=n_rep)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)

# 导出 GLB (只选 rig+mesh)
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=True,
                          export_skins=True, export_animations=False,
                          # 链骨已在上面改成 DEF- 前缀, def_bones=True 只导出 DEF-*
                          export_def_bones=True, export_influence_nb=4,
                          export_yup=True, export_apply=False)
step("export", glb_mb=round(os.path.getsize(GLB) / 1048576, 2),
     blend_mb=round(os.path.getsize(BLEND) / 1048576, 2))
with open(REPORT, "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=1)
print("STAGEB_DONE", flush=True)
