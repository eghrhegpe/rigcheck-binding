"""Find the hair-tail island(s) on 芳乃 so we know which vertices a new bone chain must own.

Prints per-connected-component: vertex count, bbox, and the top-3 driving deform bones.
Front is +Y (Tripo redo line), so the back of the head / hanging hair is -Y.
"""
import bpy, sys, json
from collections import Counter, defaultdict

src = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=src)

mesh_ob = bpy.data.objects["Fangnai_Sym_Body"]
me = mesh_ob.data
vg = mesh_ob.vertex_groups

# union-find over edges
parent = list(range(len(me.vertices)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
for e in me.edges:
    union(e.vertices[0], e.vertices[1])

comps = defaultdict(list)
for v in me.vertices:
    comps[find(v.index)].append(v.index)

def top_bones(idx_list, n=3):
    c = Counter()
    for vi in idx_list:
        for g in me.vertices[vi].groups:
            if g.weight > 0.2:
                c[vg[g.group].name] += 1
    return c.most_common(n)

rows = []
for root, idx in comps.items():
    co = [me.vertices[i].co for i in idx]
    xs = [p.x for p in co]; ys = [p.y for p in co]; zs = [p.z for p in co]
    rows.append({
        "n": len(idx),
        "bbox": [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3),
                 round(min(zs), 3), round(max(zs), 3)],
        "bones": [[b, c] for b, c in top_bones(idx)],
        "sample": idx[0],
    })
rows.sort(key=lambda r: -r["n"])

out = {"verts": len(me.vertices), "components": len(rows),
       "total_height_z": round(max(me.vertices, key=lambda v: v.co.z).co.z, 3),
       "top8": rows[:8],
       "hair_candidates": [r for r in rows if r["bbox"][2] < -0.02 and r["bbox"][5] > 0.8 and r["n"] > 200]}
print("JSON_BEGIN"); print(json.dumps(out, ensure_ascii=False)); print("JSON_END")
