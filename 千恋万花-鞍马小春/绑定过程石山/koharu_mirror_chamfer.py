"""交付网格 vs 原始网格：normal 还是 mirrored？（小春 L3b）

做法：把两边都摆进同一「参考帧」后做对称 Chamfer：
  - 参考帧 = 原自建线网格（VAST，臂沿 ±X、面朝 -Y）
  - 候选 A：交付网格绕 Z 转 +90°（臂沿 ±X、面朝 -Y）——「只是转了」
  - 候选 B：候选 A 再对 x 取反（面朝 -Y、左右互换）——「转了而且镜像了」
  点云距离小者胜。
"""
import bpy, os, sys
import numpy as np

ROOT = sys.argv[sys.argv.index("--") + 1:][0]
REF_GLB = os.path.join(ROOT, "绑定成品/koharu_textured_pbr.glb")
CAND_GLB = os.path.join(ROOT, "绑定成品/koharu_sym_animated.glb")


def load_points(path, keep_only_body=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects
              if o.type == "MESH" and len(o.data.vertices) > 100]
    m = max(meshes, key=lambda o: len(o.data.vertices))
    co = np.empty(len(m.data.vertices) * 3)
    m.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    W = np.array([m.matrix_world @ __import__("mathutils").Vector(c) for c in co])
    return W


def subsample(P, n=4000, seed=0):
    rng = np.random.RandomState(seed)
    if len(P) <= n:
        return P
    return P[rng.choice(len(P), n, replace=False)]


def chamfer(A, B, chunk=500):
    """A→B 的平均最近邻距离（单向）+ B→A，取平均"""
    def one_way(P, Q):
        tot, cnt = 0.0, 0
        for i in range(0, len(P), chunk):
            blk = P[i:i + chunk]
            d = ((blk[:, None, :] - Q[None, :, :]) ** 2).sum(axis=2)
            tot += float(np.sqrt(d.min(axis=1)).sum())
            cnt += len(blk)
        return tot / cnt
    return 0.5 * (one_way(A, B) + one_way(B, A))


ref = load_points(REF_GLB)
cand = load_points(CAND_GLB)
print("REF bbox", [round(float(x), 3) for x in ref.min(axis=0)],
      [round(float(x), 3) for x in ref.max(axis=0)])
print("CAND bbox", [round(float(x), 3) for x in cand.min(axis=0)],
      [round(float(x), 3) for x in cand.max(axis=0)])

# 候选 A：绕 Z 转 +90（x'=-y, y'=x）
th = np.radians(90)
c, s = np.cos(th), np.sin(th)


def rot_z(P, deg, mirror_x=False):
    t = np.radians(deg)
    c, s = np.cos(t), np.sin(t)
    x = P[:, 0].copy()
    y = P[:, 1].copy()
    if mirror_x:
        x = -x
    return np.stack([c * x - s * y, s * x + c * y, P[:, 2]], axis=1)


A = rot_z(cand, 90, mirror_x=False)
B = rot_z(cand, 90, mirror_x=True)

R = subsample(ref)
res = {}
for tag, P in (("normal", A), ("mirrored", B)):
    Q = subsample(P)
    res[tag] = chamfer(R, Q)
    print("CHAMFER", tag, round(res[tag], 5))
# 对照：参考网格自镜像的距离（若与上面同量级 ⇒ 该测试不判别）
ctl = chamfer(R, subsample(rot_z(ref, 0, mirror_x=True)))
print("CONTROL ref-vs-ref-mirrored", round(ctl, 5))
print("VERDICT", min(res, key=res.get), res)
