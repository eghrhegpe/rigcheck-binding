# stageB-pre：数壳（连通域）+ 骨落位对照 + 骨跟随表
# 用法（仓库根）：blender -b --factory-startup --python 本脚本 -- <stageA.blend> <out.json>
# 产出三块：
#   1) 连通壳清单（顶点数、bbox、质心）——决定「独立壳 / 焊合壳 / 硬质附件」判读
#   2) 关键 DEF 骨 rest 位 vs 各壳 bbox 落位（骨在不在肢体里，J1 前置）
#   3) 骨跟随表（docs/176 防空壳假读数）：转上游骨 → 下游 DEF 骨位移/旋转。
#      通道策略：先直接转 DEF 控制骨；若下游全 0mm（约束吞掉），切 IK_FK=1 + c_ 控制骨再试。
import sys, json
from pathlib import Path
import bpy
import math

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
if len(args) != 2:
    print(f'USAGE: blender -b --factory-startup --python {Path(__file__).name} -- <stageA.blend> <out.json>')
    sys.exit(2)
blend_path, out_json = args

bpy.ops.wm.open_mainfile(filepath=blend_path)

def log(*a):
    print('[stageB-pre]', *a)

obj = bpy.data.objects['Ninja_v4_Body']
me = obj.data
arm = bpy.data.objects['Matsuri_Rig']
mw = arm.matrix_world

# ---- 1) 连通壳（并查集按顶点）----
n = len(me.vertices)
parent = list(range(n))

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for p in me.polygons:
    vl = p.vertices
    for i in range(1, len(vl)):
        union(vl[0], vl[i])

groups = {}
for i in range(n):
    groups.setdefault(find(i), []).append(i)
shells = []
for idx, verts in groups.items():
    coords = [me.vertices[i].co for i in verts]
    xs = [c.x for c in coords]; ys = [c.y for c in coords]; zs = [c.z for c in coords]
    shells.append({
        'id': len(shells), 'verts': len(verts),
        'bbox_min': [round(min(xs),4), round(min(ys),4), round(min(zs),4)],
        'bbox_max': [round(max(xs),4), round(max(ys),4), round(max(zs),4)],
        'centroid': [round(sum(xs)/len(xs),4), round(sum(ys)/len(ys),4), round(sum(zs)/len(zs),4)],
    })
shells.sort(key=lambda s: -s['verts'])
log(f'壳数={len(shells)} top10: ' + ' | '.join(f"#{i} {s['verts']}v z{s['bbox_min'][2]:.3f}~{s['bbox_max'][2]:.3f}" for i, s in enumerate(shells[:10])))

# ---- 2) 关键 DEF 骨 rest 落位对照（world = mw @ rest matrix）----
key_bones = ['DEF-spine', 'DEF-spine.002', 'DEF-spine.004', 'DEF-spine.006',
             'DEF-shoulder.L', 'DEF-shoulder.R',
             'DEF-upper_arm.L', 'DEF-upper_arm.R',
             'DEF-forearm.L', 'DEF-forearm.R', 'DEF-hand.L', 'DEF-hand.R',
             'DEF-thigh.L', 'DEF-thigh.R', 'DEF-shin.L', 'DEF-shin.R',
             'DEF-foot.L', 'DEF-foot.R', 'DEF-breast.L', 'DEF-breast.R']

def rest_world(name):
    b = arm.data.bones[name]
    h = mw @ b.head_local
    t = mw @ b.tail_local
    return h, t

bone_report = []
for nm in key_bones:
    if nm not in arm.data.bones:
        bone_report.append({'bone': nm, 'status': 'MISSING'})
        continue
    h, t = rest_world(nm)
    host = []
    for s in shells:
        lo, hi = s['bbox_min'], s['bbox_max']
        for p in (h, t):
            if lo[0]-0.02 <= p[0] <= hi[0]+0.02 and lo[1]-0.02 <= p[1] <= hi[1]+0.02 and lo[2]-0.02 <= p[2] <= hi[2]+0.02:
                host.append(s['id'])
                break
    L = (h - t).length
    bone_report.append({
        'bone': nm,
        'head': [round(x,4) for x in h], 'tail': [round(x,4) for x in t],
        'host_shells': sorted(set(host)), 'len_mm': round(L*1000, 1),
    })
for r in bone_report:
    log(f"{r['bone']}: head={[round(x,3) for x in r.get('head', [0,0,0])]} tail={r.get('tail','?')} len={r.get('len_mm')}mm 落壳{r.get('host_shells','?')}")

# ---- 3) 骨跟随表 ----
# 先复位所有 pose 到 rest（stageA 继承的主线 blend 可能带交付时的 pose）
for pb in arm.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

DOWNSTREAM = ('DEF-upper_arm.L', 'DEF-forearm.L', 'DEF-hand.L',
              'DEF-thigh.L', 'DEF-shin.L', 'DEF-foot.L', 'DEF-spine.006')

def posed_world(name):
    b = arm.data.bones[name]
    pb = arm.pose.bones[name]
    m = mw @ b.matrix_local @ pb.matrix
    return m.translation

rest_hw = {nm: posed_world(nm) for nm in DOWNSTREAM}

DRIVERS = [
    ('DEF-shoulder.L', 'DEF-shoulder.L', 'Y轴弯 +30°'),
    ('DEF-thigh.L',    'DEF-thigh.L',    'Y轴弯 +30°'),
]
follow = {}
channel_used = {}
for probe_name, driver, label in DRIVERS:
    rest_hw = {nm: posed_world(nm) for nm in DOWNSTREAM}
    results = {}
    for channel, (bone_name, rot_axis) in {
        'DEF_direct': (driver, 1),        # 绕骨 local X（弯折方向）
        'c_FK':       (driver.replace('DEF-', 'c_'), 1),
    }.items():
        if bone_name not in arm.pose.bones:
            results[channel] = {'skip': 'bone_missing'}
            continue
        # c_ 通道需要先 FK 模式（docs/102：IK_FK 默认 0 = IK 吞 FK 键）
        if channel == 'c_FK' and 'IK_FK' in arm.keys():
            old_ikfk = arm['IK_FK']
            arm['IK_FK'] = 1.0
        pb = arm.pose.bones[bone_name]
        old_rot, old_mode = pb.rotation_euler[:], pb.rotation_mode
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = [math.radians(30), 0, 0] if rot_axis == 1 else [0, math.radians(30), 0]
        bpy.context.view_layer.update()
        deltas = {}
        for nm in DOWNSTREAM:
            wp = posed_world(nm)
            d = (wp - rest_hw[nm]).length * 1000
            deltas[nm] = round(d, 1)
        moved = [k for k, v in deltas.items() if v > 0.05]
        results[channel] = {'deltas_mm': deltas, 'moved_bones': moved, 'all_zero': not moved}
        # 复位
        pb.rotation_euler = old_rot
        pb.rotation_mode = old_mode
        if channel == 'c_FK' and 'IK_FK' in arm.keys():
            arm['IK_FK'] = old_ikfk
        bpy.context.view_layer.update()
        if not results[channel].get('all_zero'):
            channel_used[probe_name] = channel
            break
    follow[f'{probe_name} {label}'] = results

for k, v in follow.items():
    log('跟随表', k)
    for ch, r in v.items():
        log('  ', ch, 'skipped' if 'skip' in r else (r['deltas_mm'] if not r['all_zero'] else 'ALL_ZERO'))
    log('  选用通道:', channel_used.get(k, 'N/A（两通道全零或骨缺失）'))

# 复位到 rest 存盘
for pb in arm.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

result = {'shells': shells, 'bones': bone_report, 'follow': follow, 'channels': channel_used}
Path(out_json).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
log('SAVED', out_json)
print('STAGEB_PRE_JSON_PATH ' + out_json)
