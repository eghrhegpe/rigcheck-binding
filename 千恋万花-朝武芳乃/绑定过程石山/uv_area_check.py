"""芳乃实件肉眼确认：UV 面积预算块（uv_area_budget.py 读数进控制台）渲染验证。

对应工具仓 2026-12-03 提交 f3c038b（viewer_serve 拆 area_budgets 字段 + uv.js 渲染块）。
用法：python 千恋万花-朝武芳乃/.work/uv_area_check.py
自起临时 serve + CDP（样板单源 cdp_harness，docs/221），截图落本目录 uv_area_check.png。
"""
import asyncio
import os, sys, json
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
RIGCHECK = os.path.abspath(os.path.join(HERE, "..", "..", "_rigcheck"))
sys.path.insert(0, RIGCHECK)
from cdp_harness import cdp_session
from rigcheck_util import ensure_utf8_stdio
ensure_utf8_stdio()

ASSET = "千恋万花-朝武芳乃"


def main():
    async def run():
        async with cdp_session(9290, 9255, prefix="uvarea") as cdp:
            ev = cdp.ev
            checks = []
            def check(name, ok, detail=""):
                checks.append({"name": name, "ok": bool(ok), "detail": detail})
                print(("  PASS " if ok else "  FAIL ") + name + (f" — {detail}" if detail else ""))

            await cdp.emulate()
            await cdp.go(f"http://127.0.0.1:9290/?asset={quote(ASSET)}&tab=uv")
            ok = await cdp.wait('!!window.__viewerReady && document.querySelectorAll("[data-testid=vw-uv-area-wrap]").length > 0', 40)
            wrap = await ev("document.querySelectorAll('[data-testid=vw-uv-area-wrap]').length")
            check("A 面积预算块容器渲染", ok, f"wrap={wrap}")

            # 注：img.onerror 已被 bindUvExtras 绑了缺图兜底 handler（属性存在≠出错），只认 naturalWidth
            imgs = await ev("""(() => [...document.querySelectorAll('[data-testid=vw-uv-area-img]')]
              .map(i => ({w: i.naturalWidth, hidden: i.hidden, ok: i.naturalWidth > 0})))()""")
            check("B 连通件图真实加载（PNG 在盘）", len(imgs) >= 1 and all(i["ok"] for i in imgs),
                  json.dumps(imgs, ensure_ascii=False))

            rows = await ev("document.querySelectorAll('.uv-area .uv-tbl tr').length")
            check("C 壳密度表出数（顶 12 壳 × 3 版）", rows >= 12, f"rows={rows}")

            btns = await ev("document.querySelectorAll('[data-testid=vw-uv-area-btn]').length")
            check("D 多版切换按钮 ≥3（三份 area_budget 读数）", btns >= 3, f"btns={btns}")
            if btns >= 3:
                await ev("document.querySelectorAll('[data-testid=vw-uv-area-btn]')[1].click()")
                await asyncio.sleep(0.4)
                vis = await ev("""(() => [...document.querySelectorAll('.uv-area-item')]
                  .map(it => ({i: +it.dataset.i, hidden: it.hidden})))()""")
                check("E 点版本 2 切换可见项", vis[1]["hidden"] is False and vis[0]["hidden"] is True,
                      json.dumps(vis, ensure_ascii=False))

            # F 缺图提示条：PNG 在盘时不得常亮（.uv-area-hint 若写 display:block 会盖掉 hidden，2026-12-03 肉眼实锤）
            hints = await ev("""(() => [...document.querySelectorAll('.uv-area-hint')]
              .map(h => ({hidden: h.hidden, vis: h.offsetHeight > 0})))()""")
            check("F 图在盘时缺图提示条隐藏", len(hints) >= 1 and all(h["hidden"] and not h["vis"] for h in hints),
                  json.dumps(hints, ensure_ascii=False))

            await cdp.shot(os.path.join(HERE, "uv_area_check.png"))
            return {"checks": checks, "verdict": "PASS" if all(c["ok"] for c in checks) else "FAIL"}

    result = asyncio.run(run())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("VERDICT:", result["verdict"])
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
