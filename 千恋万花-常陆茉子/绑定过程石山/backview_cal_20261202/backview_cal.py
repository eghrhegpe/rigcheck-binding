# AI生成
"""backview_cal.py — 茉子私服 v1–v4 背板 IoU 标定批跑（docs/222 §四① / docs/223）

问题：back-view 轮廓 IoU 对「袖间面桥」有没有判别力？
样本：v4 背板桥 = 已实锤误判案例（s3-inspection §对照闸），v1–v3 对照。
朝向登记：四件同属 tripo3d-p2 智能网格线，Tripo 源实测面朝 +X（docs/184 轴向按生成线成族）。
自洽检查：每件 front/back 两列都跑——标签若整体错反，front/back 会成对互换，
          跨版本一致性（v1–v3 两列接近、v4 单独掉）仍在，但列名反了；用 v4 掉在哪一列判。
"""
import subprocess, sys, json, os

ROOT = r"D:\GameDev\assets-3d-model"
OUT = os.path.join(ROOT, r"千恋万花-常陆茉子\.work\backview_cal_20261202")
MESH = os.path.join(ROOT, r"千恋万花-常陆茉子\私服\生成源（tripo3d-p2）\智能网格")
VIEWS = os.path.join(ROOT, r"千恋万花-常陆茉子\私服\参考图\views")

def run(tag, model, ref, view, front=None):
    png = os.path.join(OUT, tag + ".png")
    js = os.path.join(OUT, tag + ".json")
    cmd = [sys.executable, os.path.join(ROOT, "_rigcheck", "ref_overlay.py"),
           "--model", model, "--ref", ref, "--view", view,
           "--out", png, "--json", js]
    if front:
        cmd += ["--front", front]
    pr = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    ok = os.path.isfile(js)
    d = json.load(open(js, encoding="utf-8")) if ok else {}
    print(f"{tag:<10} rc={pr.returncode} iou={d.get('iou')} "
          f"torso={d.get('torso_width_err_mean')} clip={d.get('model_clipped')} "
          f"warn={[w[:40] for w in d.get('warnings', [])][:2]}")
    if not ok:
        tail = (pr.stdout + pr.stderr).strip().splitlines()[-4:]
        print("   " + " | ".join(tail))

# 1) 最终版零回归：茉子交付 GLB 正面（对照 baseline/matsuri_front.json 的判定数字）
run("reg_matsuri",
    os.path.join(ROOT, r"千恋万花-常陆茉子\绑定成品\matsuri_tripo_animated.glb"),
    os.path.join(ROOT, r"千恋万花-常陆茉子\校服\参考图\原始立绘\常陆茉子-原立绘.png"),
    "front")

# 2) 八连跑：v1–v4 × {front, back}，朝向登记 +X
for v in ("v1", "v2", "v3", "v4"):
    obj = os.path.join(MESH, f"常陆茉子-私服-{v}.obj")
    for view in ("front", "back"):
        run(f"{v}_{view}", obj, os.path.join(VIEWS, view + ".png"), view, front="+X")
