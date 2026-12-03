# -*- coding: utf-8 -*-
"""Texel-density comparison:
   TRI route: each part has its OWN texture of known size -> texels per part
   QUAD route: one shared 1024^2 (or 4096^2) atlas -> texels per part depend on UV area share.
Compute the tri route's per-part texture sizes and the effective texel budget vs a 4096 atlas.
"""
import json, os, collections
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
sizes=json.load(open(os.path.join(OUT,"_src_tex_sizes.json")))
print("TRI_PARTS_WITH_TEX", len(sizes))
hist=collections.Counter()
for k,v in sizes.items():
    w,h=v
    hist[w]+=1
print("SIZE_HIST", dict(sorted(hist.items())))
tot=sum(w*h for w,h in sizes.values())
print("TRI_TOTAL_TEXELS", tot, "=", tot/1e6, "Mpx")
print("TRI_MAX_TEXEL", max(w*h for w,h in sizes.values()))
for k in ["tripo_part_0","tripo_part_1","tripo_part_23","tripo_part_22","tripo_part_12","tripo_part_43"]:
    if k in sizes: print("  ",k, sizes[k], "->", sizes[k][0]*sizes[k][1], "texels")
# a single 4096 atlas
print("ONE_4096_ATLAS", 4096*4096, "texels")
print("RATIO_atlas_over_tri_total", round(4096*4096/tot,2))
# face parts (head region likely part_0..part_3)
face_parts=[k for k in sizes if sizes[k][0]<=128]
print("PARTS_AT_<=128px", len(face_parts))
