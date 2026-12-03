from PIL import Image
import os, base64
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
im=Image.open(os.path.join(OUT,"quad_ref","quad_uvlayout.png")).convert("RGB")
print("QUAD_LAYOUT_SIZE", im.size)
im2=im.resize((1024,1024), Image.LANCZOS)
im2.save(os.path.join(OUT,"quad_uvlayout_1024.png"))
b=base64.b64encode(open(os.path.join(OUT,"quad_uvlayout_1024.png"),"rb").read()).decode()
open(os.path.join(OUT,"quad_b64.txt"),"w").write(b)
print("B64_LEN",len(b))
