# -*- coding: utf-8 -*-
"""Count UV islands in the QUAD route's uv-layout.png (black wireframe on white)
and in the triangle route's atlas, by connected-component labelling of the wire pixels."""
from PIL import Image
import numpy as np, os, sys

OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"

def count_islands(path, thresh=128, dilate=1):
    im=Image.open(path).convert("L")
    a=np.array(im)
    ink=(a<thresh)
    # dilate so anti-aliased wire lines connect
    for _ in range(dilate):
        p=np.pad(ink,1)
        ink=(p[1:-1,1:-1]|p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:])
    H,W=ink.shape
    lab=np.zeros((H,W),dtype=np.int32)
    cid=0
    from collections import deque
    for y in range(0,H,2):
        for x in range(0,W,2):
            if ink[y,x] and lab[y,x]==0:
                cid+=1
                q=deque([(y,x)]); lab[y,x]=cid
                while q:
                    cy,cx=q.popleft()
                    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        ny,nx=cy+dy,cx+dx
                        if 0<=ny<H and 0<=nx<W and ink[ny,nx] and lab[ny,nx]==0:
                            lab[ny,nx]=cid; q.append((ny,nx))
    sizes=np.bincount(lab.ravel())[1:]
    sizes=sizes[sizes>0]
    return cid, sorted(sizes, reverse=True)

for name,path in [("QUAD_uvlayout", os.path.join(OUT,"quad_ref","quad_uvlayout.png"))]:
    n,sz=count_islands(path)
    print(name, "wire_components", n, "top", sz[:10], "total_ink_px", sum(sz))
