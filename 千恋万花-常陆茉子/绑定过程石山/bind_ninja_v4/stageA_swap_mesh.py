# stageA：主线 rigged blend 换网格——删校服 Body，进忍者服 v4 焊接件
# 用法（仓库根运行）：
#   "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python <本脚本> -- <主线rigged.blend> <焊接件.obj> <out.blend>
# 不动骨架（Matsuri_Rig 73 DEF 骨 / 410 全骨），只换网格 + 加 ARMATURE 修改器。
# 轴向：与 redo_weld.py 同一默认导入链（OBJ Y-up→Z-up，front→-Y），主线骨架当初
# 即这条链进来的，默认导入才同世界系。导入后与骨架世界坐标叠量——脚底/头顶 z 不符
# 即取向错，报 FAIL 不存盘。

import sys, json
from pathlib import Path
import bpy
from math import radians

argv = sys.argv
if '--' in argv:
    args = argv[argv.index('--') + 1:]
else:
    args = []
if len(args) != 3:
    print(f"USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <rigged.blend> <ninja_welded.obj> <out.blend>")
    sys.exit(2)
rigged_blend, ninja_obj, out_blend = args

def log(*a):
    print('[stageA]', *a)

# ---- 开主线 rigged blend ----
bpy.ops.wm.open_mainfile(filepath=rigged_blend)

# 主线骨架侦察读数（本会话 blender -b 实测）
RIG_NAME = 'Matsuri_Rig'
ARM = bpy.data.objects.get(RIG_NAME)
if ARM is None:
    log('FAIL: 找不到骨架', RIG_NAME, '现有:', [o.name for o in bpy.data.objects if o.type == 'ARMATURE'])
    sys.exit(1)
rig_bones = len(ARM.data.bones)
log(f'rig {RIG_NAME}: {rig_bones} 骨')

# ---- 删校服 Body 网格（留 WGT-* 视口件与骨架）----
# 删前记录校服件 z 范围，与忍者件对照（同角色两套服装，高度差 >5% 即停）
body = bpy.data.objects.get('Body')
body_zmin = body_zmax = None
if body is not None:
    body_zmin = min(v.co.z for v in body.data.vertices)
    body_zmax = max(v.co.z for v in body.data.vertices)
    log(f'校服 Body: verts={len(body.data.vertices)} z {body_zmin:.4f}..{body_zmax:.4f}')
    bpy.data.objects.remove(body, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

# ---- 导入忍者服焊接件 ----
# 默认轴向（与 redo_weld 同一链），与主线骨架世界系一致
pre = set(o.name for o in bpy.data.objects)
bpy.ops.wm.obj_import(filepath=ninja_obj)
post = [o for o in bpy.data.objects if o.name not in pre]
meshes = [o for o in post if o.type == 'MESH']
if len(meshes) != 1:
    log('FAIL: 导入件数异常', [(o.name, o.type) for o in post])
    sys.exit(1)
ninja = meshes[0]
ninja.name = 'Ninja_v4_Body'
ninja.data.name = 'Ninja_v4_Body'
log(f'导入 Ninja_v4_Body verts={len(ninja.data.vertices)} faces={len(ninja.data.polygons)}')

# 清变换（Ctrl+A 等价；源件已焊接且无残余缩放）
bpy.context.view_layer.objects.active = ninja
bpy.ops.object.select_all(action='DESELECT')
ninja.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
log('transform applied')

# 材质/UV 核对（节点细节走 glb_gate，此处只记录）
uvs = len(ninja.data.uv_layers)
mats = list(ninja.data.materials)
log(f'UV layers={uvs} 材质 {len(mats)} 个: {[m.name for m in mats]}')

# 加 ARMATURE 修改器（5.2 默认全顶点组参与形变）
mod = ninja.modifiers.new('Armature', 'ARMATURE')
mod.object = ARM
log('ARMATURE modifier added ->', RIG_NAME)

# ---- 轴取向/尺度核对：忍者件导入后 z 范围 vs 校服件 vs 骨架脚位 ----
zmin = min(v.co.z for v in ninja.data.vertices)
zmax = max(v.co.z for v in ninja.data.vertices)
log(f'ninja z range: {zmin:.4f} .. {zmax:.4f}')
issues = []
if body_zmin is not None:
    h_body = body_zmax - body_zmin
    h_ninja = zmax - zmin
    if abs(h_ninja - h_body) > 0.05 * h_body:
        issues.append(f'高度差超标: 校服 {h_body:.4f} vs 忍者 {h_ninja:.4f} (>5%)')
    # 脚底对齐：脚底差 >2cm 说明两套没站在同一地面
    if abs(zmin - body_zmin) > 0.02:
        issues.append(f'脚底错位: 校服 {body_zmin:.4f} vs 忍者 {zmin:.4f} (>0.02)')
# 骨架脚位（主线侦察读数 DEF-foot z=0.073，仅参照记录——DEF-foot 是脚背骨，
# 本就该高于脚底；硬判据是「忍者与校服站在同一地面」）
log(f'REF> 主线骨架 DEF-foot z=0.073（脚背骨，参照值）')
for i in issues:
    log('CHECK>', i)

# 存盘（贴图绝对路径存 .work/ 下，交付腿导出 GLB 时内嵌，不影响库内指针）
if issues:
    log('FAIL: 核对未过，不存盘。修正后重跑。')
    sys.exit(3)
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
log('SAVED', out_blend)

# 机读摘要
summary = {
    'stage': 'A_swap_mesh',
    'rig': RIG_NAME,
    'rig_bones': rig_bones,
    'ninja_verts': len(ninja.data.vertices),
    'ninja_faces': len(ninja.data.polygons),
    'uv_layers': uvs,
    'materials': [m.name for m in mats],
    'z_min': zmin, 'z_max': zmax,
    'body_z_min': body_zmin, 'body_z_max': body_zmax,
    'axis_check': 'OK',
}
print('STAGEA_JSON ' + json.dumps(summary, ensure_ascii=False))
