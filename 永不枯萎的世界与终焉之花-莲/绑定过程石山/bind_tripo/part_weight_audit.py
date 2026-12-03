import bpy, sys
from collections import Counter, defaultdict
W=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.open_mainfile(filepath=W+"/lian_rtt.blend")
m=bpy.data.objects["LianBody"]
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.name=="Lian_Rig")
vg={g.index:g.name for g in m.vertex_groups}
slots=[s.material.name if s.material else "?" for s in m.material_slots]
# 顶点 -> 材质(多数票)
votes=defaultdict(Counter)
for p in m.data.polygons:
    for v in p.vertices:
        votes[v][p.material_index]+=1
v2mat={v:c.most_common(1)[0][0] for v,c in votes.items()}
print("PM|distinct mats assigned:", len(set(v2mat.values())))
part_stat=defaultdict(lambda: {"verts":0,"rigid":0,"lead":Counter()})
for v in m.data.vertices:
    vi=v.index
    st=part_stat[slots[v2mat.get(vi,0)]]
    st["verts"]+=1
    gs=sorted(((g.weight, vg.get(g.group,"?")) for g in v.groups if g.weight>0.001), reverse=True)
    if not gs: continue
    st["lead"][gs[0][1]]+=1
    if len(gs)==1 and gs[0][0]>0.99: st["rigid"]+=1
rows=[]
for mat,st in part_stat.items():
    if st["verts"]<30: continue
    top=st["lead"].most_common(1)[0] if st["lead"] else ("?",0)
    rows.append((st["rigid"]/max(st["verts"],1), mat.replace("tripo_part_","p").replace("_material",""), st["verts"], st["rigid"], f"{top[0]}:{top[1]*100//max(st['verts'],1)}%"))
rows.sort(reverse=True)
rows2=sorted([r for r in rows if r[2]>200], key=lambda r:-r[3])
for r in rows2[:10]:
    print("PW2|rigid=%3d%% %-10s verts=%5d rigid=%5d lead=%s"%(r[0]*100,r[1],r[2],r[3],r[4]))
print("PW|刚性吸附占比 Top12:")
for r in rows[:12]:
    print("PW|rigid=%3d%% %-10s verts=%5d rigid=%5d lead=%s"%(r[0]*100,r[1],r[2],r[3],r[4]))
print("PW|total rigid=%d"%sum(s['rigid'] for s in part_stat.values()))
