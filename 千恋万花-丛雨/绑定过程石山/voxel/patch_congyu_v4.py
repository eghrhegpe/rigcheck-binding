# -*- coding: utf-8 -*-
"""补上第一轮因 MISS 中断而没打的两个配色后处理（头发薄荷绿 / 和服藏青）。"""
import pathlib, sys
root = pathlib.Path(__file__).resolve().parent / "congyu-voxel" / "character"

def edit(name, old, new):
    p = root / name
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    if old not in t:
        if new in t: print("SKIP", name); return
        print("MISS", name); sys.exit(1)
    p.write_text(t.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("OK", name)

edit("hair-colors.mjs",
"""  hair: '#bac3c9',
  crown: '#bec7cd',
  rear: '#adb8c1',
  rearLight: '#bec9d1',
  rearDeep: '#9cabb7',
  sideShade: '#a8b6c2',
  fringeLight: '#d0d7dc',
  fringeShade: '#a4b2bf',""",
"""  hair: '#cfe3cd',
  crown: '#dcecd8',
  rear: '#bcd6bb',
  rearLight: '#d5e7d1',
  rearDeep: '#a3c1a2',
  sideShade: '#b6d2b4',
  fringeLight: '#eaf3e6',
  fringeShade: '#bcd5ba',""")

edit("tonal-colors.mjs",
"""  bodicePanel: '#2b3039',
  coatPanel: '#3a4049',
  coatSide: '#282d35',
  sleeveTop: '#30363f',
  sleevePanel: '#2b3039',
  sleeveCuff: '#353b44',
  shoeTop: '#343a43',
  shoeToe: '#2b3039',""",
"""  bodicePanel: '#2c2d46',
  coatPanel: '#383a58',
  coatSide: '#242540',
  sleeveTop: '#2f3050',
  sleevePanel: '#2a2b46',
  sleeveCuff: '#353659',
  shoeTop: '#3b2f24',
  shoeToe: '#2c231b',""")
print("COLOR PATCH DONE")
