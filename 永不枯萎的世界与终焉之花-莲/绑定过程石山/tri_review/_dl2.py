import urllib.request, os
from PIL import Image
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
url="https://modelscope-studios.oss-cn-zhangjiakou.aliyuncs.com/aigc/text-to-image/e3a23ced-37ec-447c-99ed-3566ecf604b5.png"
req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
data=urllib.request.urlopen(req, timeout=120).read()
open(os.path.join(OUT,"quad_repaint_raw.png"),"wb").write(data)
im=Image.open(os.path.join(OUT,"quad_repaint_raw.png")).convert("RGB")
print("QUAD_REPAINT_SIZE", im.size)
im.save(os.path.join(OUT,"quad_repaint_view.png"))
# side-by-side: quad-layout repaint  vs  tri-atlas repaint
a=Image.open(os.path.join(OUT,"quad_repaint_raw.png")).convert("RGB").resize((512,512), Image.LANCZOS)
b=Image.open(os.path.join(OUT,"atlas_repaint_raw.png")).convert("RGB").resize((512,512), Image.LANCZOS)
c=Image.new("RGB",(1034,512),(20,20,24)); c.paste(a,(0,0)); c.paste(b,(522,0))
c.save(os.path.join(OUT,"CMP_REPAINT.png")); print("SAVED CMP_REPAINT.png")
