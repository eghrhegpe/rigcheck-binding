# 头发壳两条验收（docs/174 §三 口径，GLB 侧量）
#   A) 抬相邻骨 30° → 头发壳位移应 = 0（头发只跟头骨，不被肩带走）
#   B) 转头 60°      → 头发在头骨（DEF-spine.006）局部空间残差应 ≈ 0
# 踩坑（docs/174 §三注）：to_mesh() 返回 object 局部坐标，必须乘 matrix_world；
#   第一版忘了乘，算出 620mm 假残差误判「头发脱节」。
# 用法：blender -b --factory-startup --python 本脚本 -- <glb> <out.json>
import sys, json, math
from pathlib import Path
import bpy
import numpy as np

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <glb> <out.json>')
    sys.exit(2)
glb, out_json = args

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
print(f'[accept] glb={glb}')
print(f'[accept] arm={arm.name} mesh={mesh.name} verts={len(mesh.data.vertices)}')
print(f'[accept] mesh.matrix_world identity = {all(abs(mesh.matrix_world[i][j] - (1.0 if i==j else 0.0)) < 1e-9 for i in range(4) for j in range(4))}')

# 头发壳 = 权重含 DEF-shell01_* 的顶点
vg_names = [g.name for g in mesh.vertex_groups]
shell_vgs = {i for i, nm in enumerate(vg_names) if 'shell' in nm.lower()}
hair_idx = set()
for v in mesh.data.vertices:
    for g in v.groups:
        if g.group in shell_vgs and g.weight > 0.01:
            hair_idx.add(v.index)
hair_idx = sorted(hair_idx)
print(f'[accept] 头发壳顶点 {len(hair_idx)}（顶点组 {sorted(vg_names[i] for i in shell_vgs)}）')
if not hair_idx:
    print('NO_SHELL_VTX'); sys.exit(3)

def posed_hair_coords():
    """评估后头发顶点世界坐标（depsgraph 求值，含蒙皮）"""
    dg = bpy.context.evaluated_depsgraph_get()
    oe = mesh.evaluated_get(dg)
    me = oe.to_mesh()
    co = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    mw = np.array(mesh.matrix_world)
    world = co @ mw[:3, :3].T + mw[:3, 3]     # object 局部 → 世界（docs/174 坑）
    oe.to_mesh_clear()
    return world[hair_idx]

def bone_pose_matrix(name):
    """骨的世界位姿矩阵。
    pose_bone.matrix 已是相对 armature 对象空间的全局位姿（rest 时 == bone.matrix_local），
    再乘一次 matrix_local 会让 rest/posed 两侧口径不一致 → 假残差上千毫米。
    """
    pb = arm.pose.bones[name]
    return np.array(arm.matrix_world) @ np.array(pb.matrix)

def clear_pose():
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()

def set_rot(name, axis, deg):
    pb = arm.pose.bones[name]
    pb.rotation_mode = 'XYZ'
    e = [0.0, 0.0, 0.0]
    e[axis] = math.radians(deg)
    pb.rotation_euler = e

result = {'glb': glb, 'armature': arm.name, 'mesh': mesh.name,
          'hair_verts': len(hair_idx), 'shell_vgroups': sorted(vg_names[i] for i in shell_vgs)}

# ---------- A) 抬相邻骨（肩）30° → 头发壳位移 ----------
clear_pose(); bpy.context.view_layer.update()
rest_hair = posed_hair_coords()
NEIGHBOR_CANDS = ['DEF-shoulder.L', 'DEF-shoulder.R', 'DEF-upper_arm.L', 'DEF-upper_arm.R']
A = {}
for bn in NEIGHBOR_CANDS:
    if bn not in arm.pose.bones:
        continue
    for axis, aname in ((0, 'X'), (1, 'Y'), (2, 'Z')):
        for sign in (1, -1):
            clear_pose()
            set_rot(bn, axis, 45 * sign)
            bpy.context.view_layer.update()
            p = posed_hair_coords()
            d = np.linalg.norm(p - rest_hair, axis=1) * 1000
            key = f'{bn} {aname}{"+" if sign>0 else "-"}{abs(45*sign)}'
            A[key] = {'max_mm': float(d.max()), 'mean_mm': float(d.mean()),
                      'moved_gt_1mm': int((d > 1.0).sum())}
clear_pose(); bpy.context.view_layer.update()
# 肩骨本级联动（真能动的骨才有意义）：记录转肩时肩骨自身是否真的动了
result['A_neighbor_lift'] = A
if A:
    worstA = max(A.items(), key=lambda kv: kv[1]['max_mm'])
    result['A_worst'] = {'key': worstA[0], **worstA[1]}

# ---------- B) 转头 60° → 头骨局部空间残差 ----------
HEAD_BONE = 'DEF-spine.006'
if HEAD_BONE not in arm.pose.bones:
    HEAD_BONE = next((b.name for b in arm.pose.bones if b.name.startswith('DEF-spine')), None)
result['B_head_bone'] = HEAD_BONE
if HEAD_BONE:
    clear_pose(); bpy.context.view_layer.update()
    rest_hair = posed_hair_coords()
    M_rest = bone_pose_matrix(HEAD_BONE)
    Minv_rest = np.linalg.inv(M_rest)
    res = {}
    for axis, aname in ((0, 'X'), (1, 'Y'), (2, 'Z')):
        for sign in (1, -1):
            clear_pose()
            set_rot(HEAD_BONE, axis, 60 * sign)
            bpy.context.view_layer.update()
            p = posed_hair_coords()
            M_pose = bone_pose_matrix(HEAD_BONE)
            Minv_pose = np.linalg.inv(M_pose)
            # 残差 = 局部空间位移：pose 局部 - rest 局部
            local_rest = rest_hair @ Minv_rest[:3, :3].T + Minv_rest[:3, 3]
            local_pose = p @ Minv_pose[:3, :3].T + Minv_pose[:3, 3]
            d = np.linalg.norm(local_pose - local_rest, axis=1) * 1000
            res[f'{aname}{"+" if sign>0 else "-"}{abs(60*sign)}'] = {
                'max_mm': float(d.max()), 'mean_mm': float(d.mean()),
                'p99_mm': float(np.quantile(d, 0.99))}
    clear_pose(); bpy.context.view_layer.update()
    result['B_head_local_residual'] = res
    if res:
        worstB = max(res.items(), key=lambda kv: kv[1]['max_mm'])
        result['B_worst'] = {'key': worstB[0], **worstB[1]}

json.dump(result, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('[accept] A_worst:', json.dumps(result.get('A_worst'), ensure_ascii=False))
print('[accept] B_worst:', json.dumps(result.get('B_worst'), ensure_ascii=False))
print('[accept] saved', out_json)
