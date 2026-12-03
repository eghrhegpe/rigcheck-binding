"""有符号体积（winding 手性）+ bounds，对比 refit OBJ 与交付 GLB。只读，不写仓库文件。
用法：blender -b --python koharu_chirality_winding.py -- <obj> <glb>
"""
import bpy, sys, os
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]


def read(path, fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt == "obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    mesh = max((o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.vertices) > 100),
               key=lambda o: len(o.data.vertices))
    co = np.empty(len(mesh.data.vertices) * 3)
    mesh.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = np.array(mesh.matrix_world)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    sv = None
    ntri = 0
    if len(mesh.data.polygons):
        acc = []
        nv = len(co)
        for p in mesh.data.polygons:
            vs = [int(v) for v in p.vertices]
            vs = [v for v in vs if 0 <= v < nv]
            for i in range(1, len(vs) - 1):
                acc.extend((vs[0], vs[i], vs[i + 1]))
        k = len(acc)
        if k > 0:
            tv = co[np.array(acc, dtype=np.int64)].reshape(-1, 3)
            a, b, c = tv[:, 0], tv[:, 1], tv[:, 2]
            sv = float((a[:, 0] * (b[:, 1] * c[:, 2] - b[:, 2] * c[:, 1])
                       + a[:, 1] * (b[:, 2] * c[:, 0] - b[:, 0] * c[:, 2])
                       + a[:, 2] * (b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0])).sum() / 6.0)
            ntri = k // 3
    return dict(bmn=co.min(axis=0).tolist(), bmx=co.max(axis=0).tolist(),
                signed_vol=sv, ntri=ntri, nvert=len(co))


r = read(os.path.abspath(argv[0]), "obj")
print("RESULT_OBJ", {k: (round(v, 8) if isinstance(v, float) else v) for k, v in r.items()})
g = read(os.path.abspath(argv[1]), "glb")
print("RESULT_GLB", {k: (round(v, 8) if isinstance(v, float) else v) for k, v in g.items()})
rsv, gsv = r["signed_vol"], g["signed_vol"]
print("VOLUME_RATIO_GLB_DIV_OBJ", round(gsv / rsv, 6) if rsv else None)
print("CHIRALITY_SAME_SIGN", bool(rsv * gsv > 0))
# GLB 相对 OBJ 的变换（若为纯反射，det=-1）
rmn, rmxx = np.array(r["bmn"]), np.array(r["bmx"])
gmn, gmx = np.array(g["bmn"]), np.array(g["bmx"])
print("OBJ_extent", (rmxx - rmn).tolist(), "GLB_extent", (gmx - gmn).tolist())
