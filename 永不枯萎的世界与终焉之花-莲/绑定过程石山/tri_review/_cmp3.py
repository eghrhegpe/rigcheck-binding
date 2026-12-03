from PIL import Image
import os
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
files=[("B_orig_threeq.png","1_tri_original"),("A_atlas_threeq.png","2_tri_atlas_repack"),("C_quad_threeq.png","3_quad_route")]
imgs=[]
for f,lab in files:
    p=os.path.join(OUT,f)
    if os.path.exists(p):
        im=Image.open(p).convert("RGB")
        imgs.append((lab,im))
    else: print("MISSING",f)
if imgs:
    w,h=imgs[0][1].size
    c=Image.new("RGB",(w*len(imgs)+12*(len(imgs)-1),h),(18,18,22))
    for i,(lab,im) in enumerate(imgs): c.paste(im,(i*(w+12),0))
    c=c.resize((c.width//2,c.height//2),Image.LANCZOS)
    c.save(os.path.join(OUT,"CMP_ALL3.png")); print("SAVED CMP_ALL3.png",c.size)
