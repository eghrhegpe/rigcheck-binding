"""小春：网格/权重 与 骨架 的相对朝向取证。

问题：交付件 koharu_sym_animated.glb 的网格面朝 +X（4 视图实测），
      但骨架脚趾骨指向 +Y（facing.py），两者差 90°。

本脚本回答：
  1) 每个交付件的网格 bbox / 臂轴 / 腿轴；
  2) 骨架自报的面朝与臂轴；
  3) 「硬权重视点离自己的骨轴超过 8 cm」的占比，在网格绕 Z 旋转
     0/±90/180 各种情形下各是多少 —— 若某个 90° 姿态让占比塌回正常，
     说明权重是照着「网格未旋转」的那一姿态烤的，网格是转错的那一方。
"""
import bpy, json, os, sys
import numpy as np

ROOT = sys.argv[sys.argv.index("--") + 1:][0]

FILES = [
    ("sym", "绑定成品/koharu_sym_animated.glb"),
    ("tripo", "绑定成品/koharu_tripo_animated.glb"),
    ("pbr", "绑定成品/koharu_textured_pbr.glb"),
    ("old", "绑定成品/koharu_animated.glb"),
]


def seg_dist(p, a, b):
    """点到线段的最短距离。"""
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom < 1e-12:
        return float(np.linalg.norm(p - a))
    t = float(np.dot(p - a, ab) / denom)
    t = max(0.0, min(1.0, t))
    return float(np.linalg.norm(p - (a + t * ab)))


def rot_z(co, deg, pivot):
    t = np.radians(deg)
    c, s = np.cos(t), np.sin(t)
    x = co[:, 0] - pivot[0]
    y = co[:, 1] - pivot[1]
    return np.stack([pivot[0] + c * x - s * y, pivot[1] + s * x + c * y, co[:, 2]], axis=1)


def analyze(tag, relpath):
    path = os.path.join(ROOT, relpath)
    if not os.path.exists(path):
        return {"tag": tag, "file": relpath, "error": "missing"}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    scene = bpy.context.scene
    objs = list(scene.objects)

    meshes = [o for o in objs if o.type == "MESH"]
    arms = [o for o in objs if o.type == "ARMATURE"]

    out = {"tag": tag, "file": relpath, "meshes": [], "armature": None}

    all_co = []
    for o in meshes:
        nv = len(o.data.vertices)
        co = np.empty(nv * 3)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        w = np.array([o.matrix_world @ __import__("mathutils").Vector(c) for c in co])
        all_co.append(w)
        out["meshes"].append({
            "name": o.name, "verts": nv,
            "bbox_min": [round(float(x), 4) for x in w.min(axis=0)],
            "bbox_max": [round(float(x), 4) for x in w.max(axis=0)],
        })
    W = np.concatenate(all_co) if all_co else np.zeros((0, 3))
    if len(W):
        out["mesh_bbox_min"] = [round(float(x), 4) for x in W.min(axis=0)]
        out["mesh_bbox_max"] = [round(float(x), 4) for x in W.max(axis=0)]
        # 臂轴判据：手臂带内 |x|max vs |y|max
        band = W[(W[:, 2] > 0.6 * W[:, 2].max()) & (W[:, 2] < 0.95 * W[:, 2].max())]
        if len(band):
            out["arm_band_absmax"] = {"x": round(float(np.abs(band[:, 0]).max()), 4),
                                      "y": round(float(np.abs(band[:, 1]).max()), 4),
                                      "z": round(float(np.abs(band[:, 2]).max()), 4)}
            out["arm_axis"] = "X" if np.abs(band[:, 0]).max() > np.abs(band[:, 1]).max() else "Y"

    if not arms:
        return out
    arm = arms[0]
    bones = {b.name: b for b in arm.data.bones}
    mat = arm.matrix_world

    def seg(name):
        b = bones.get(name)
        if b is None:
            return None
        return np.array(mat @ b.head_local), np.array(mat @ b.tail_local)

    # 骨架自报朝向
    for side in (".L", ".R"):
        t = seg("DEF-toe" + side)
        f = seg("DEF-foot" + side)
        if t and f:
            d = t[0] - f[0]
            out.setdefault("rig_facing", {})[side] = [round(float(x), 4) for x in d]
            break
    ua = seg("DEF-upper_arm.L")
    if ua:
        out["rig_arm_axis"] = [round(float(x), 4) for x in (ua[1] - ua[0])]

    # 顶点-骨轴距离（硬权重顶点）
    segs = {}
    for n, b in bones.items():
        if not n.startswith("DEF-"):
            continue
        if not b.use_deform:
            continue
        segs[n] = (np.array(mat @ b.head_local), np.array(mat @ b.tail_local))
    out["n_def_bones"] = len(segs)

    recs = []
    for o in meshes:
        nv = len(o.data.vertices)
        co = np.empty(nv * 3)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        Wv = np.array([o.matrix_world @ __import__("mathutils").Vector(c) for c in co])
        for v in o.data.vertices:
            if not v.groups:
                continue
            best = max(v.groups, key=lambda g: g.weight)
            if best.weight < 0.9:
                continue
            name = o.vertex_groups[best.group].name
            s = segs.get(name)
            if s is None:
                continue
            recs.append((Wv[v.index], s))
    out["n_hard_verts"] = len(recs)
    if not recs:
        return out

    pivot_options = {
        "origin": np.array([0.0, 0.0, 0.0]),
        "bbox_center": np.array([float(W[:, 0].mean()), float(W[:, 1].mean()), 0.0]),
    }
    res = {}
    for pname, piv in pivot_options.items():
        for deg in (0, 90, -90, 180):
            far = 0
            tot = 0
            for p, s in recs:
                pp = rot_z(p[None, :], deg, piv)[0]
                tot += 1
                if seg_dist(pp, s[0], s[1]) > 0.08:
                    far += 1
            res[f"{pname}/rot{deg}"] = round(far / max(tot, 1), 4)
    out["far_ratio_by_mesh_rotation"] = res
    return out


rep = []
for tag, rel in FILES:
    r = analyze(tag, rel)
    rep.append(r)
    print(json.dumps(r, ensure_ascii=False, indent=1))

outp = os.path.join(ROOT, ".work", "koharu_axis_diag.json")
with open(outp, "w", encoding="utf-8") as f:
    json.dump(rep, f, ensure_ascii=False, indent=1)
print("WROTE", outp)
