"""莲版岛骨链: 只给「主导骨=头颈 但 重心在头以下」的孤岛补链(坏根判定), 根骨=DEF-spine.003(chest)
   方法 = docs/200 add_island_bones 沿主轴布链 + 顶点按轴参数线性渐变
   验证1: 每根骨 head/tail 到岛顶点最近距离; 验证2: 沿链权重渐变直方"""
import bpy, sys, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = ARGS[0], ARGS[1]
SEG = 4
bpy.ops.wm.open_mainfile(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name == "Lian_Rig")
ob = bpy.data.objects["LianBody"]
me = ob.data
N = len(me.vertices)
co = np.empty(N*3); me.vertices.foreach_get("co", co); co = co.reshape(-1,3)
ed = np.empty(len(me.edges)*2, dtype=np.int64); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1,2)

# 坐标空间: 网格局部 → 骨架空间 (不换算骨会摆进空气, 教训见 117/300)
to_arm = arm.matrix_world.inverted() @ ob.matrix_world
import numpy as _np
_M = _np.array(to_arm)
co_arm = co @ _M[:3,:3].T + _M[:3,3]

# 连通分量
parent = np.arange(N)
def find(x):
    while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
    return x
for a,b in ed:
    ra,rb=find(a),find(b)
    if ra!=rb: parent[rb]=ra
lab=np.array([find(i) for i in range(N)])
# 每顶点主导骨
vgmap={}
for g in ob.vertex_groups: vgmap[g.index]=g.name
lead=np.full(N,"",dtype=object)
rigid=np.zeros(N,bool)
deform=set(b.name for b in arm.data.bones if b.use_deform)
for v in me.vertices:
    gs=sorted(((gr.weight, vgmap.get(gr.group,"")) for gr in v.groups if gr.weight>0.001), reverse=True)
    if gs: lead[v.index]=gs[0][1]
    if len(gs)==1 and gs[0][0]>0.99: rigid[v.index]=True

# 岛级判定: 重心z<0.85 且 >50% 顶点主导骨在头颈(spine.004/005/006) → 坏根
HEAD=set(f"DEF-spine.00{i}" for i in (4,5,6))
islands=[i for i in np.unique(lab) if (lab==i).sum()>=150]
plan=[]
for i in islands:
    sel=np.where(lab==i)[0]
    # 「骨不贴身」判据: 主导骨线段距离>5cm 的顶点占比 (绑错位特征; 贴头发的头骨合法不误伤)
    from mathutils import Vector as _V
    bones={b.name:(b.head_local,b.tail_local) for b in arm.data.bones if b.use_deform}
    def segd(p0,nm):
        h,t=bones[nm]; h=_np.array(h); t=_np.array(t); ab=t-h; L2=(ab*ab).sum()
        tt=_np.clip(((p0-h)@ab)/max(L2,1e-12),0,1)
        return _np.linalg.norm(p0-h-ab*tt[:,None],axis=1)
    p_arm=co_arm[sel]
    far=0
    for v_ in sel:
        if lead[v_] and lead[v_] in bones:
            if segd(p_arm[_np.where(sel==v_)[0][0]:_np.where(sel==v_)[0][0]+1], lead[v_])[0]>0.05: far+=1
        elif not lead[v_]: far+=1
    frac_far=far/len(sel)
    p=co_arm[sel]
    cz=float(p[:,2].mean())
    if frac_far>0.3 and 150<=len(sel)<=800:   # 大壳 heat 已覆盖, 只修小配件岛
        plan.append((i,sel,p,cz,frac_far))
        print(f"BADROOT island {i}: verts={len(sel)} center_z={cz:.3f} far-from-lead={frac_far:.0%}")
print("PLAN", len(plan), "islands to chain")

if plan:
    bpy.context.view_layer.objects.active=arm
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb=arm.data.edit_bones
    ROOT="DEF-spine.003"  # chest 段; 头颈以下挂躯干
    report=[]
    for k,(i,sel,p,cz,fh) in enumerate(plan):
        c=p.mean(axis=0); d=p-c
        w,v=np.linalg.eigh(d.T@d); axis=v[:,np.argmax(w)]
        if axis[2]<0: axis=-axis
        tt=p@axis
        t=(tt-tt.min())/max(1e-9,(tt.max()-tt.min()))
        # 骨链: 沿轴从 min 到 max, SEG 段, 厚度用该岛顶点到轴线的均方根近似骨长半径
        lo,hi=tt.min(),tt.max()
        prev=None; created=[]
        for s in range(SEG):
            # 贴面布骨: 骨端点取该段顶点云上下半均值 (PCA 弦会穿空心壳, 骨必须落在几何体内)
            m0=sel[(tt>=lo+(hi-lo)*s/SEG)&(tt<lo+(hi-lo)*(s+0.5)/SEG)]
            m1=sel[(tt>=lo+(hi-lo)*(s+0.5)/SEG)&(tt<lo+(hi-lo)*(s+1)/SEG)]
            if len(m0)==0 or len(m1)==0: continue
            pa=co_arm[m0].mean(axis=0); pb=co_arm[m1].mean(axis=0)
            e=eb.new(f"ISL{k}_seg{s}")
            e.head=Vector(pa); e.tail=Vector(pb); e.use_deform=True
            if prev: e.parent=prev; e.use_connect=True
            else:
                r=eb.get(ROOT) or eb.get("DEF-spine"); e.parent=r; e.use_connect=False
            created.append(e); prev=e
        # 权重: 顶点按 t 线性分给相邻两段
        gmap={g.name:g for g in ob.vertex_groups}
        for nm in [e.name for e in created]:
            if nm not in gmap: ob.vertex_groups.new(name=nm)
        gmap={g.name:g for g in ob.vertex_groups}
        for j,v in enumerate(sel):
            vi=int(v)
            t0=t[j]*(SEG-1e-6)
            s0=int(t0); w1=t0-s0
            n0=f"ISL{k}_seg{s0}"; n1=f"ISL{k}_seg{s0+1}"
            if n0 not in gmap or (s0+1<SEG and n1 not in gmap):
                continue   # 该段没建成骨: 保留旧权, 别制造零权重顶点 (weighted<verts = 全局 no-weights)
            # 先清旧权: 不清的话旧主导骨 1.0 还挂着, 新旧各占 50%, 形变几乎不变
            for gr in me.vertices[vi].groups:
                old=vgmap.get(gr.group)
                if old and not old.startswith("ISL"):
                    gmap[old].add([vi], 0.0, "REPLACE")
            if s0+1<SEG:
                gmap[n0].add([vi], 1.0-w1, "REPLACE")
                gmap[n1].add([vi], w1, "REPLACE")
            else:
                gmap[n0].add([vi], 1.0, "REPLACE")   # 轴端点: w1≈1 而 seg4 不存在, 全给末段
        # 验证1: 骨到岛顶点距离
        dists=[]
        for e in created:
            seg_p=p
            h=np.array(e.head); tl=np.array(e.tail)
            dd=np.minimum(np.linalg.norm(seg_p-h,axis=1), np.linalg.norm(seg_p-tl,axis=1))
            dists.append(float(dd.min()))
        # 验证2: 渐变(每段的主导顶点数)
        hist=Counter= {}
        for j,v in enumerate(sel):
            t0=t[j]*(SEG-1e-6); s0=int(t0)
            hist[s0]=hist.get(s0,0)+1
        report.append((k,len(sel),[round(x,4) for x in dists],hist))
        print(f"CHAIN island {i}: {SEG} bones  head_dist_min={['%.1fmm'%(x*1000) for x in dists]}  t_hist={hist}")
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
