# -*- coding: utf-8 -*-
"""把银灰母版改造成丛雨体素版：只动配色 + 删耳/尾 + 加腰带。"""
import re, pathlib, sys

root = pathlib.Path(__file__).resolve().parent / "congyu-voxel" / "character"
def rd(p): return p.read_text(encoding="utf-8").replace("\r\n", "\n")
def wr(p, t): p.write_text(t, encoding="utf-8", newline="\n")

def edit(name, pairs):
    p = root / name
    t = rd(p)
    for old, new in pairs:
        old = old.replace("\r\n", "\n")
        if old not in t:
            print("MISS", name, repr(old[:70])); sys.exit(1)
        t = t.replace(old, new, 1)
    wr(p, t)
    print("OK", name)

pal = ("export const palette={" + "skin:'#f6e2d6',hair:'#cfe3cd',hairLight:'#eaf3e6',hairShade:'#a9c6a8',"
       "backHairLight:'#c4dcc0',backHairDeep:'#93b493',sideHairShade:'#b6d2b4',hairSoftLight:'#eef6ea',"
       "hairSoftShade:'#bcd5ba',coat:'#20242b',coatLight:'#30353c',lining:'#7a2430',trim:'#cfd3d6',"
       "eyeWhite:'#f7f5ef',eyeHighlight:'#ffffff',irisUpper:'#6d3f8f',iris:'#8b5aa8',irisLower:'#a071bd',"
       "dark:'#241f2e',sole:'#2a2119',ear:'#505b66',obi:'#a8322f',butterfly:'#4a2b6b'};")
p = root / "model.mjs"
t = rd(p)
t2 = re.sub(r"export const palette=\{[^\n]*?\};", pal, t, count=1)
if t2 == t: print("SKIP model.mjs palette (already 丛雨)")
else: wr(p, t2); print("OK model.mjs palette")

edit("model.mjs", [
 ("""   // Pointed ears, firm silhouette rooted in the skull cap.
   for(let y=44;y<=51;y++){const width=Math.max(1,4-Math.floor((y-44)/2)),cx=sign*(7+Math.floor((y-44)/3));box(cx-width,cx+width,y,y,-3,0,'ear','Ears');if(y<50)box(cx-width+1,cx+width-1,y,y,1,1,'hairLight','Ears');}""",
  """   // 丛雨无兽耳：Ears 部件整体删除。"""),
 (""" // Bind tail straight rearwards from the pelvis; geometry follows three longitudinal joints.
 for(let t=0;t<=13;t++){
  const z=-3-t,w=t<3?1:t<10?2:Math.max(1,Math.floor((13-t)/2)),cy=14;
  for(let x=-w;x<=w;x++)for(let y=cy-w;y<=cy+w;y++)if(Math.abs(x)+Math.abs(y-cy)<=w+1)
   put(x,y,z,t>=11?'hairLight':x===-w?'hair':'hairShade','Tail');
 }""",
  """ // 丛雨无尾巴：Tail 部件整体删除。"""),
 ("""box(-4,4,17,17,3,3,'coatLight','Shorts');box(-1,0,17,17,4,4,'trim','Shorts');""",
  """box(-4,4,16,17,3,3,'obi','Shorts');box(-4,4,16,17,4,4,'obi','Shorts');box(-1,0,17,17,4,4,'trim','Shorts');"""),
 ("""box(5,8,40,40,8,8,'dark','Clips');box(6,9,42,42,7,7,'dark','Clips');""",
  """box(5,8,40,40,8,8,'butterfly','Clips');box(6,9,42,42,7,7,'butterfly','Clips');box(4,4,41,41,8,8,'butterfly','Clips');box(9,9,41,41,8,8,'butterfly','Clips');"""),
])

edit("hair-colors.mjs", [(
"""export const hairPalette = {
  hair: '#bac3c9',
  crown: '#bec7cd',
  rear: '#adb8c1',
  rearLight: '#bec9d1',
  rearDeep: '#9cabb7',
  sideShade: '#a8b6c2',
  fringeLight: '#d0d7dc',
  fringeShade: '#a4b2bf',
};""",
"""export const hairPalette = {
  hair: '#cfe3cd',
  crown: '#dcecd8',
  rear: '#bcd6bb',
  rearLight: '#d5e7d1',
  rearDeep: '#a3c1a2',
  sideShade: '#b6d2b4',
  fringeLight: '#eaf3e6',
  fringeShade: '#bcd5ba',
};""")])

edit("tonal-colors.mjs", [(
"""export const tonalPalette = {
  bodicePanel: '#2b3039',
  coatPanel: '#3a4049',
  coatSide: '#282d35',
  sleeveTop: '#30363f',
  sleevePanel: '#2b3039',
  sleeveCuff: '#353b44',
  shoeTop: '#343a43',
  shoeToe: '#2b3039',""",
"""export const tonalPalette = {
  bodicePanel: '#2c2d46',
  coatPanel: '#383a58',
  coatSide: '#242540',
  sleeveTop: '#2f3050',
  sleevePanel: '#2a2b46',
  sleeveCuff: '#353659',
  shoeTop: '#3b2f24',
  shoeToe: '#2c231b',""")])
print("PATCH DONE")
