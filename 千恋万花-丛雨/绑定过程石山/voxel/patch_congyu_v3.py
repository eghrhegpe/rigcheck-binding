# -*- coding: utf-8 -*-
import re, pathlib
p = pathlib.Path(__file__).resolve().parent / "congyu-voxel" / "character" / "model.mjs"
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
t2 = re.sub(r"(// 丛雨无尾巴[^\n]*\n)[ \t]*\}\n", r"\1", t, count=1)
print("stray brace removed:", t2 != t)
p.write_text(t2, encoding="utf-8", newline="\n")
