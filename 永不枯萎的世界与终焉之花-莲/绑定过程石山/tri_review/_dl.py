import urllib.request, os
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
url="https://modelscope-studios.oss-cn-zhangjiakou.aliyuncs.com/aigc/text-to-image/ed521b12-8d56-4a39-8fca-73bdcbed8cbd.png"
req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
data=urllib.request.urlopen(req, timeout=120).read()
open(os.path.join(OUT,"atlas_repaint_raw.png"),"wb").write(data)
print("DOWNLOADED", len(data))
from PIL import Image
im=Image.open(os.path.join(OUT,"atlas_repaint_raw.png")).convert("RGB")
print("SIZE", im.size)
im.resize((1024,1024), Image.LANCZOS).save(os.path.join(OUT,"atlas_repaint_1024.png"))
print("DONE")
