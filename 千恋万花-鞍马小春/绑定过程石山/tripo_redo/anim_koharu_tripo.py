"""【已收敛到公共实现】tripo_anim_apply.py（2026-11-29）。

本文件原为手抄版（与另外 4 份只差配置行），现改为薄壳——**旧调用路径不变**：
    blender -b --factory-startup --python <本文件> -- [--out-glb P --out-blend P]

原手抄版归档在同目录 `_orig/`。收敛前后输出 GLB **sha256 逐字节一致**（idle+walk 打键 → NLA → 导 GLB，见 `docs/136` §三）。
公共脚本：`_rigcheck/tripo_anim_apply.py`
"""
import os
import runpy
import sys

ASSET = "千恋万花-鞍马小春"
SHARED = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "_rigcheck", "tripo_anim_apply.py")

_rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--asset" not in _rest:
    _rest += ["--asset", ASSET]
sys.argv = [sys.argv[0], "--"] + _rest
runpy.run_path(SHARED, run_name="__main__")
