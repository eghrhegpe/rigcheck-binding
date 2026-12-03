from PIL import Image
import os
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
for n in ["atlas_resampled","atlas_parts_guide"]:
    im=Image.open(os.path.join(OUT,n+".png"))
    im2=im.resize((1024,1024), Image.LANCZOS)
    im2.save(os.path.join(OUT,n+"_prev.png"))
    print(n, im.size)
