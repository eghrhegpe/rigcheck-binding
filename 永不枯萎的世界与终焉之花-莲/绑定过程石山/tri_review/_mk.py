from PIL import Image
import os
OUT=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\.work\tri_review"
im=Image.open(os.path.join(OUT,"atlas_repaint_raw.png")).convert("RGB")
im.save(os.path.join(OUT,"atlas_repaint_view.png"))
print("SAVED", im.size)
