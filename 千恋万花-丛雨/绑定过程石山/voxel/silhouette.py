from PIL import Image
import numpy as np
img = Image.open(r"D:\GameDev\assets-3d-model\千恋万花-丛雨\常服-三视图\原图\congyu.png").convert("RGB")
arr = np.array(img)
print("IMG", arr.shape)
# 背景是近白；判据：RGB 全部 > 235
bg = (arr[:,:,0]>235)&(arr[:,:,1]>235)&(arr[:,:,2]>235)
mask = ~bg
print("MASK px", int(mask.sum()), "of", mask.size, f"{100*mask.sum()/mask.size:.1f}%")
rows = np.where(mask.any(1))[0]
print("ROW range", rows.min(), rows.max(), "height", rows.max()-rows.min()+1)
# 每行宽度剖面（每 40 px 采样）
print("PROFILE (y, xmin, xmax, width, nholes)")
prev=None
for y in range(rows.min(), rows.max()+1, 40):
    xs = np.where(mask[y])[0]
    if len(xs)==0: continue
    # 数这一行有几段连续（手臂和身体分开 = 2-3 段）
    breaks = np.where(np.diff(xs)>1)[0]
    segs = len(breaks)+1
    print(f"  y={y:4d} x=[{xs.min():4d},{xs.max():4d}] w={xs.max()-xs.min()+1:4d} segs={segs}")
