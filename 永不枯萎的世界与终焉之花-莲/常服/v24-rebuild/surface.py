"""Run with Blender Python after motion.mjs snapshot export."""
import json
import os
from collections import Counter
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import closest_point_on_tri
from mathutils.bvhtree import BVHTree


def inspect(radius, frame):
    data = json.loads((Path(os.environ["LIAN_FRAME_DIR"]) / f"sit-{radius}-{frame}.json").read_bytes())
    points, weights = zip(*data["vertices"])
    points = [Vector(p) * 1000 for p in points]
    indices = data["indices"]
    faces = list(zip(indices[::3], indices[1::3], indices[2::3]))
    joints = data["joints"]
    tails = [Vector(j["tail"]) * 1000 for j in joints]
    axes = [(Vector(tuple(s["start"].values())) * 1000, Vector(tuple(s["end"].values())) * 1000)
            for s in data["segments"]]

    def axis_dist(point):
        def distance(a, b):
            d = b - a
            t = max(0, min(1, (point - a).dot(d) / d.length_squared))
            return (point - a - t * d).length
        return min(distance(*axis) for axis in axes)

    def select(prefix, threshold):
        return {i for i, w in enumerate(weights)
                if sum(v for k, v in w.items() if k.startswith(prefix)) > threshold}

    def surface(ids):
        tris = [f for f in faces if all(i in ids for i in f)]
        return tris, BVHTree.FromPolygons(points, tris, all_triangles=True)

    skirt = select(tuple(f"SKIRT-{j}-" for j in range(8)), .5)
    cloth, tree = surface(skirt)
    deepest = min(skirt, key=lambda i: axis_dist(points[i]))
    print(radius, frame, "deepest", deepest, round(axis_dist(points[deepest]), 2), weights[deepest])
    if radius == 60 and frame == 57:
        assert deepest == data["witness"]
        rigid = {k: Vector(v)*1000 for k, v in data["rigid"].items()}
        blended = sum((weights[deepest][k]*v for k, v in rigid.items()), Vector())
        assert (blended - points[deepest]).length < .001
        for k, v in rigid.items():
            tail = tails[next(i for i, j in enumerate(joints) if j["child"] == k)]
            print(k, "axis / offset / blended-to-tail mm",
                  [round(d, 2) for d in (axis_dist(v), (v-tail).length, (blended-tail).length)])
    for side in "LR":
        leg, body = surface(select("DEF-thigh" + side, .8))
        pairs = tree.overlap(body)
        crossed = {a for a, b in pairs}
        ids = {i for a in crossed for i in cloth[a]}
        dominant = Counter(max(weights[i], key=weights[i].get) for i in ids)
        print(side, len(leg), len(crossed), len(ids), dominant,
              "nearest", round(body.find_nearest(points[deepest])[3], 2))
        if ids:
            def uncovered(face):
                tri = [points[i] for i in face]
                return all((closest_point_on_tri(t, *tri) - t).length > j["hit"]*1000
                           for t, j in zip(tails, joints))
            print("whole faces outside", sum(uncovered(cloth[a]) for a in crossed),
                  "root-free", sum(all("SKIRT-ROOT" not in weights[i] for i in cloth[a]) for a in crossed))
            distances = sorted(min((points[i] - t).length for t in tails) for i in ids)
            print("tail mm", [round(distances[i], 2) for i in (0, len(ids)//2, -1)],
                  "outside", sum(d > 20 for d in distances),
                  "root", sum(weights[i].get("SKIRT-ROOT", 0) > 0 for i in ids))
    if radius and frame:
        print("gaps mm", [(j["bone"], round(min(j["gaps"])*1000, 2)) for j in joints])


for r in (0, 39, 60):
    for t in (0, 57):
        inspect(r, t)
