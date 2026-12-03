from PIL import Image
import os, base64
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
im=Image.open(os.path.join(OUT,"atlas_final.png")).convert("RGB")
im=im.resize((1024,1024), Image.LANCZOS)
im.save(os.path.join(OUT,"atlas_1024.png"))
b=base64.b64encode(open(os.path.join(OUT,"atlas_1024.png"),"rb").read()).decode()
open(os.path.join(OUT,"atlas_b64.txt"),"w").write(b)
print("B64_LEN",len(b))
