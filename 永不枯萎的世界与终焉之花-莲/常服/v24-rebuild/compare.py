"""Compare identical v24 surface masks across in-memory skinning trials."""
import json
import os
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

root = Path(os.environ["LIAN_TRIAL_DIR"])
meta = json.loads((root / "faces.json").read_bytes())
cloth, left, right = meta["faces"]
print("eligible vertices", meta["changed"], "faces", len(cloth), len(left), len(right))
assert (len(left), len(right)) == (814, 822)
ids = np.unique(cloth)


def intersections(xyz):
    points = (xyz * 1000).tolist()

    def tree(faces):
        return BVHTree.FromPolygons(points, faces, all_triangles=True)

    skirt = tree(cloth)
    return [len({a for a, _ in skirt.overlap(tree(side))}) for side in (left, right)]


for motion in ("rest", "walk", "left", "right", "sit"):
    for power in ((1, "bare", "bound") if os.getenv("LIAN_MID") else (1, 2, 0.5)):
        frames = np.memmap(root / f"{motion}-{power}.bin", dtype="<f4", mode="r",
                           shape=(120, len(meta["ids"]), 3))
        if power == 1:
            baseline = frames
        if power == "bare":
            assert np.array_equal(frames, baseline)
        counts = np.array([intersections(frame) for frame in frames])
        if motion == "sit" and power == 1:
            assert counts[57].tolist() == [278, 243]
        shift = max(np.linalg.norm(a[ids]-b[ids], axis=1).max() for a, b in zip(frames, baseline))
        print(motion, power, "sum LR", counts.sum(axis=0), "peak", counts.sum(axis=1).max(),
              "f57", counts[57], "max shift mm", round(float(shift)*1000, 2), flush=True)
