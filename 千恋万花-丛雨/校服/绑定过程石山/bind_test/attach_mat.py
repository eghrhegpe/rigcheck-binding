# 薄壳（2026-12-12 收编）
#
# 本体已收进 `rigcheck-binding/_shared/attach_mat.py`。此处、丛雨神刀服、
# 朝武芳乃居家服三处原为逐字全文副本（各 2060 字节、各 10 处引用），
# 各带一遍「法线颜色直连 Normal 又被 NormalMap 覆盖 + 同一张法线图载入两次」的旧写法。
#
# 调用方式不变：
#   blender --background --python attach_mat.py -- <stageB.blend> <MTL_DIR> <out.glb>
import runpy
import pathlib

_TARGET = pathlib.Path(__file__).resolve().parents[4] / "_shared" / "attach_mat.py"
runpy.run_path(str(_TARGET), run_name="__main__")
