from PIL import Image
import os
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
for a,b,o in [("B_orig_threeq.png","A_atlas_threeq.png","CMP_threeq.png"),
               ("B_orig_front.png","A_atlas_front.png","CMP_front.png")]:
    ia=Image.open(os.path.join(OUT,a)).convert("RGB"); ib=Image.open(os.path.join(OUT,b)).convert("RGB")
    w,h=ia.size
    c=Image.new("RGB",(w*2+12,h),(20,20,24)); c.paste(ia,(0,0)); c.paste(ib,(w+12,0))
    c=c.resize((c.width//2,c.height//2),Image.LANCZOS); c.save(os.path.join(OUT,o)); print("SAVED",o)
