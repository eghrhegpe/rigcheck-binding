"""align_check.py — v7 渲染 vs 立绘 投影对齐校验（docs/005 标准法）

目的：不靠目测，直接量 v7 渲图的人物轮廓跟立绘人物轮廓能不能对齐。
对齐好 → 投影取色落位准（贴图颜色来自正确立绘区域）；错位 → 颜色采错部件。

方法：
  1. 各图提取人物 mask（非背景像素）；
  2. 各裁到人物 bbox，归一化到 H=640（保持宽高比，居中贴到同宽画布）；
  3. 叠加：v7 mask 染品红、立绘 mask 染青绿，重叠区变暗灰。
     IoU = 重叠像素 / 并集像素，越接近 1 越对齐。
产物：align_front.png / align_back.png（上下叠：立绘 | v7 | overlay）+ IoU 数字。
"""
import numpy as np
from PIL import Image

WORK = "千恋万花-马庭芦花/.work"
ART = "千恋万花-马庭芦花/和服-三视图"

def person_mask(img):
    """非背景像素 mask。黑底(v7渲)→亮度阈值；白底(立绘)→亮度阈值反向。
    lum 先归一化到 0–1（PIL RGB array 是 0–255）。"""
    a = np.array(img.convert("RGB")).astype(np.float32) / 255.0
    lum = a.mean(axis=2)
    h, w = lum.shape
    corners = np.concatenate([
        lum[:20, :20].ravel(), lum[:20, -20:].ravel(),
        lum[-20:, :20].ravel(), lum[-20:, -20:].ravel()])
    bg = float(np.median(corners))
    if bg < 0.3:  # 黑底
        return lum > 0.12
    else:          # 白底/米底
        return lum < 0.80

def crop_norm(mask, rgb, H=640):
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return None, None
    y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1
    m = mask[y0:y1, x0:x1]
    c = rgb[y0:y1, x0:x1]
    h, w = m.shape
    # 按高缩放到 H
    s = H / h
    nw = max(1, int(round(w * s)))
    mi = Image.fromarray((m*255).astype(np.uint8)).resize((nw, H), Image.BILINEAR)
    ci = Image.fromarray(c.astype(np.uint8)).resize((nw, H), Image.BILINEAR)
    return np.array(mi) > 127, np.array(ci)

def overlay(mA, cA, mB, cB):
    """两 mask 叠加：A 品红、B 青绿、重叠暗灰。返回 RGB 图 + IoU。"""
    H = max(mA.shape[0], mB.shape[0])
    W = max(mA.shape[1], mB.shape[1])
    def pad(m):
        out = np.zeros((H, W), bool)
        y0 = (H - m.shape[0])//2; x0 = (W - m.shape[1])//2
        out[y0:y0+m.shape[0], x0:x0+m.shape[1]] = m
        return out
    mA_p, mB_p = pad(mA), pad(mB)
    inter = (mA_p & mB_p).sum()
    union = (mA_p | mB_p).sum()
    iou = inter / max(union, 1)
    out = np.zeros((H, W, 3), np.uint8)
    out[...] = 20
    out[mA_p & ~mB_p] = (220, 40, 160)   # 只 A：品红（v7）
    out[mB_p & ~mA_p] = (40, 200, 160)   # 只 B：青绿（立绘）
    out[mA_p & mB_p]  = (90, 90, 110)    # 重叠：暗灰
    return out, float(iou), int(inter), int(union)

def run(tag, art_path, v7_path):
    art = Image.open(art_path)
    v7 = Image.open(v7_path)
    mA0 = person_mask(v7);  cA0 = np.array(v7.convert("RGB"))
    mB0 = person_mask(art); cB0 = np.array(art.convert("RGB"))
    mA, cA = crop_norm(mA0, cA0)
    mB, cB = crop_norm(mB0, cB0)
    ov, iou, inter, union = overlay(mA, cA, mB, cB)
    # 三联：立绘 | v7 | overlay
    def fit(img_arr, H=640):
        im = Image.fromarray(img_arr)
        w = int(round(im.width * H / im.height))
        return im.resize((w, H))
    imArt = fit(cB); imV7 = fit(cA); imOv = fit(ov)
    total_w = imArt.width + imV7.width + imOv.width + 20
    canvas = Image.new("RGB", (total_w, 660), (30, 30, 30))
    canvas.paste(imArt, (0, 10)); canvas.paste(imV7, (imArt.width+10, 10)); canvas.paste(imOv, (imArt.width+imV7.width+20, 10))
    out = f"{WORK}/align_{tag}.png"
    canvas.save(out)
    print(f"[align] {tag}: IoU={iou:.3f} inter={inter} union={union} -> {out}")
    return iou

if __name__ == "__main__":
    run("front", f"{ART}/马庭芦花_T姿势_front.png", f"{WORK}/v7_front.png")
    run("back",  f"{ART}/马庭芦花_T姿势_back.png",  f"{WORK}/v7_back.png")
