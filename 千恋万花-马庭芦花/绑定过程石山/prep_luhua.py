"""马庭芦花 v4 预处理: 导入 OBJ → 焊 0.1mm → 重算法线(外侧) → 非流形/连通块读数 → landmark 提取."""
import bpy, json, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = argv[0]
OUT_JSON = argv[1]

log = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
mesh = bpy.context.object
log["import"] = {"verts": len(mesh.data.vertices), "polys": len(mesh.data.polygons)}

# 焊 0.1mm
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
log["weld"] = {"verts": len(mesh.data.vertices), "polys": len(mesh.data.polygons)}

me = mesh.data
# 连通块
visited = set()
islands = []
for i in range(len(me.vertices)):
    if i in visited:
        continue
    stack = [i]; comp = set()
    while stack:
        v = stack.pop()
        if v in visited:
            continue
        visited.add(v); comp.add(v)
        for e in me.edges:
            pass
    # too slow with edge scan; use vertex neighbors via linked faces instead
    islands.append(comp)
log["islands_slow_skip"] = True

# 用 bmesh 更快
import bmesh
bm = bmesh.new(); bm.from_mesh(me)
nonmanifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
bm.free()
log["nonmanifold_edges"] = nonmanifold_edges

# 连通块 (bmesh walk)
bm = bmesh.new(); bm.from_mesh(me)
seen = set(); sizes = []
bm.verts.ensure_lookup_table()
for v in bm.verts:
    if v.index in seen or v.tag:
        continue
    stack = [v]; n = 0
    while stack:
        w = stack.pop()
        if w.tag:
            continue
        w.tag = True; n += 1
        for e in w.link_edges:
            o = e.other_vert(w)
            if not o.tag:
                stack.append(o)
    sizes.append(n)
bm.free()
sizes.sort(reverse=True)
log["islands"] = {"count": len(sizes), "largest": sizes[:5], "tiny_lt10": sum(1 for s in sizes if s < 10)}

# landmark: bbox + 关键分位
zs = sorted(v.co.z for v in me.vertices)
xs = [v.co.x for v in me.vertices]
def q(arr, p):
    return arr[int(len(arr) * p)]
log["bbox"] = {
    "z_min": zs[0], "z_max": zs[-1], "height": zs[-1] - zs[0],
    "x_min": min(xs), "x_max": max(xs), "x_span": max(xs) - min(xs),
}
ys = [v.co.y for v in me.vertices]
log["bbox"]["y_min"] = min(ys); log["bbox"]["y_max"] = max(ys)

# 手臂指尖: x 极值处的顶点簇 (T-pose 假设)
arm_r = [v.co for v in me.vertices if v.co.x > log["bbox"]["x_max"] - 0.02]
arm_l = [v.co for v in me.vertices if v.co.x < log["bbox"]["x_min"] + 0.02]
if arm_r:
    log["arm_R_tip"] = {"z_avg": sum(c.z for c in arm_r) / len(arm_r),
                        "x_max": max(c.x for c in arm_r)}
if arm_l:
    log["arm_L_tip"] = {"z_avg": sum(c.z for c in arm_l) / len(arm_l),
                        "x_min": min(c.x for c in arm_l)}
# 腿: z<0.45 的 x 范围 (脚)
feet = [v.co for v in me.vertices if v.co.z < zs[0] + 0.05]
if feet:
    log["feet"] = {"x_min": min(c.x for c in feet), "x_max": max(c.x for c in feet)}

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=1)
print("PREP_DONE", json.dumps(log, ensure_ascii=False))
