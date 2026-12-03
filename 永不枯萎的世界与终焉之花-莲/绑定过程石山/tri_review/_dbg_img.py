# -*- coding: utf-8 -*-
import bpy, os, shutil, numpy as np
OUT  = r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
p = os.path.join(OUT,"atlas_final.png")
print("EXISTS", os.path.exists(p), os.path.getsize(p) if os.path.exists(p) else 0)
ascii_p = r"C:\Users\zhujieling11\AppData\Local\Temp\atlas_final.png"
shutil.copy(p, ascii_p)
print("COPIED")
bpy.ops.wm.read_factory_settings(use_empty=True)
i1=bpy.data.images.load(p)
print("IMG_CN", i1.source, i1.size[:], "has_data", i1.has_data)
i2=bpy.data.images.load(ascii_p)
print("IMG_ASCII", i2.source, i2.size[:], "has_data", i2.has_data)
try:
    px=np.empty(i2.size[0]*i2.size[1]*4,dtype=np.float32); i2.pixels.foreach_get(px)
    a=px.reshape(i2.size[1],i2.size[0],4)
    print("MEAN_RGB", a[:,:,:3].reshape(-1,3).mean(axis=0), "NONZERO_FRAC", float((a[:,:,:3].reshape(-1,3).sum(axis=1)>0.01).mean()))
except Exception as e:
    print("PIXFAIL", e)
# also check the PNG file header
with open(p,'rb') as f: head=f.read(32)
print("HEAD", head[:8], head[12:16], head[16:24])
print("DONE")
