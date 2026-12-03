# -*- coding: utf-8 -*-
"""v2：按标记删块，避免缩进猜错。只做未完成的三处几何改动。"""
import re, pathlib, sys
root = pathlib.Path(__file__).resolve().parent / "congyu-voxel" / "character"
p = root / "model.mjs"
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")

def drop_block(t, start, end, repl):
    lines = t.split("\n")
    i = next((k for k, L in enumerate(lines) if start in L), None)
    if i is None: return t, False
    j = i
    while j < len(lines) and end not in lines[j]: j += 1
    if j >= len(lines): raise SystemExit("no end marker for " + start)
    return "\n".join(lines[:i] + [repl] + lines[j+1:]), True

t, ok1 = drop_block(t, "// Pointed ears", "'Ears');}", "  // 丛雨无兽耳：Ears 部件整体删除。")
t, ok2 = drop_block(t, "// Bind tail", "put(x,y,z,t>=11", "  // 丛雨无尾巴：Tail 部件整体删除。")
print("ears", ok1, "tail", ok2)

n = len(t)
t = re.sub(r"box\(-4,4,17,17,3,3,'coatLight','Shorts'\);box\(-1,0,17,17,4,4,'trim','Shorts'\);",
           "box(-4,4,16,17,3,3,'obi','Shorts');box(-4,4,16,17,4,4,'obi','Shorts');box(-1,0,17,17,4,4,'trim','Shorts');", t)
print("obi", len(t) != n)
n = len(t)
t = re.sub(r"box\(5,8,40,40,8,8,'dark','Clips'\);box\(6,9,42,42,7,7,'dark','Clips'\);",
           "box(5,8,40,40,8,8,'butterfly','Clips');box(6,9,42,42,7,7,'butterfly','Clips');box(4,4,41,41,8,8,'butterfly','Clips');box(9,9,41,41,8,8,'butterfly','Clips');", t)
print("clips", len(t) != n)
p.write_text(t, encoding="utf-8", newline="\n")
print("V2 DONE")
