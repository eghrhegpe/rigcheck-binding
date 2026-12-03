"""几何关系测试：交付 GLB 网格 与 refit OBJ 网格 是否相差一个纯轴反射（y 反号）。
只读，不写仓库文件。
用法：blender -b --python koharu_chirality_geotest.py -- <obj> <glb>
"""
import bpy, os, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]


def load_co(path, fmt):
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
    return co @ mw[:3, :3].T + mw[:3, 3]


obj_co = load_co(os.path.abspath(argv[0]), "obj")
glb_co = load_co(os.path.abspath(argv[1]), "glb")
print("OBJ vertices", obj_co.shape, "GLB vertices", glb_co.shape)
print("OBJ bounds  min", obj_co.min(axis=0).round(8).tolist(), "max", obj_co.max(axis=0).round(8).tolist())
print("GLB bounds  min", glb_co.min(axis=0).round(8).tolist(), "max", glb_co.max(axis=0).round(8).tolist())

cands = {
    "identity": glb_co,
    "neg_y": glb_co * np.array([1.0, -1.0, 1.0]),
    "neg_z": glb_co * np.array([1.0, 1.0, -1.0]),
    "neg_x": glb_co * np.array([-1.0, 1.0, 1.0]),
}
n = min(len(obj_co), len(glb_co), 20000)
obj_s = obj_co[:n]
for name, cand in cands.items():
    cand_s = cand[:n]
    d = float(np.max(np.min(np.linalg.norm(obj_s[:, None, :] - cand_s[None, :, :], axis=2), axis=1)))
    dmean = float(np.mean(np.min(np.linalg.norm(obj_s[:, None, :] - cand_s[None, :, :], axis=2), axis=1)))
    print(f"MATCH {name}: mean_nn={dmean:.6f} max_nn={d:.6f}")
