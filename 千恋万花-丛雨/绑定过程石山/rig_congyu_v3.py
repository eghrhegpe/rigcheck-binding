"""丛雨 v3 绑骨（轴向修正重做）：网格绕 Z 转 -90° 对齐小春规范系 → Rigify 链式摆位 → 删 face → heat → 补岛权 → GLB.

v1/v2 根因错误：照抄小春模板时把臂链/腿链摆到 ±X，但丛雨原始系是「脸朝 +X、手臂沿 ±Y 水平、腿 ±Y 分开」，
四肢骨根本没进肢体（154mm 全落 DEF-spine 躯干，anim「干净」是骨不在位的假象）。
修正：原始系 (x,y,z) 绕 Z 转 -90° → (y,-x,z)，得 脸→-Y、臂→±X、腿→±X 分开，与小春同系，复用其摆骨结构。
实测 landmark（转换后系，身高 1.0）：
  臂 z≈0.73 水平；肩 x0.10 肘 x0.24 腕 x0.34 手尖 x0.39（mitten 短指）
  腿 x≈±0.055 分开, y≈-0.04；髋 z0.42 膝 z0.24 踝 z0.05；脚尖朝 -Y
  髋 z0.42 腰 0.50 胸 0.63 颈底 0.76 颈 0.80 头底 0.85 头顶 1.0
  脸朝 -Y（头 x 极值转后落 -Y）
face 子树删（FACE_KEEP 对照实验已定论，见 docs/201-congyu_rigify_redo_2026-11-28.md §二）。
"""
import bpy, json, os
import numpy as np
from mathutils import Vector, Matrix
from math import radians

ROOT = "D:/GameDev/assets-3d-model/千恋万花-丛雨/.work"
SRC_BLEND = os.path.join(ROOT, "congyu_welded.blend")
OUT_BLEND = os.path.join(ROOT, "congyu_rigged_v3.blend")
OUT_GLB = os.path.join(ROOT, "congyu_rigged_v3.glb")
REPORT = os.path.join(ROOT, "rigging_report_v3.json")

log = {"variant": "congyu v3 axis-fixed (rot -90 Z), chain-walk metarig, face removed", "steps": []}
def step(name, **kw):
    rec = {"step": name}; rec.update(kw); log["steps"].append(rec)
    print(f"[CG] {name}: {json.dumps(rec, ensure_ascii=False)[:250]}", flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
mesh = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = mesh

# 轴向对齐：绕 Z 转 -90° 并 apply
mesh.rotation_euler = (0, 0, radians(-90))
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

co = np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get("co", co); co = co.reshape(-1,3)
height = float(co[:,2].max() - co[:,2].min())
step("import_rot", verts=len(co), height=round(height,4),
     xspan=[round(co[:,0].min(),3),round(co[:,0].max(),3)],
     yspan=[round(co[:,1].min(),3),round(co[:,1].max(),3)])

# --- 转换后自检：臂应沿 ±X 水平、z≈0.73；腿 ±X 分开、脸 -Y ---
x,y,z = co[:,0],co[:,1],co[:,2]
handc = co[np.abs(x)>0.30]
step("verify", arm_z=round(float(handc[:,2].mean()),3), arm_xmax=round(float(np.abs(x).max()),3),
     leg_sep_x=round(float(np.median(np.abs(x[(z<0.30)&(z>0.05)]))),3))

bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.object.armature_human_metarig_add()
arm = bpy.context.object; arm.name = "Congyu_Metarig"
scale = height / max(b.tail_local.z for b in arm.data.bones)
arm.scale = (scale,)*3
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
arm.location = (0, 0, 0)
bpy.context.view_layer.update()

bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
def descendants(root_name):
    out=[]; stack=[eb[root_name]]
    while stack:
        b=stack.pop()
        for c in b.children:
            if c.name not in [o.name for o in out]: out.append(c); stack.append(c)
    return out
face_tree = descendants("spine.006")
old_s2_tail = eb["spine.002"].tail.copy()
breast = [eb[n] for n in ("breast.L","breast.R") if n in eb]

# 脊柱链（只改 z）
for n,(z0,z1) in [("spine",(0.42,0.50)),("spine.001",(0.50,0.57)),
                  ("spine.002",(0.57,0.63)),("spine.003",(0.63,0.76))]:
    b=eb[n]; b.head.z, b.tail.z = z0, z1
eb["spine.004"].head = eb["spine.003"].tail.copy(); eb["spine.004"].tail.z = 0.80
eb["spine.005"].head = eb["spine.004"].tail.copy(); eb["spine.005"].tail.z = 0.85
eb["spine.006"].head = eb["spine.005"].tail.copy(); eb["spine.006"].tail.z = float(co[:,2].max())
for b in face_tree:
    eb.remove(b)
d_breast = eb["spine.002"].tail - old_s2_tail
for b in breast:
    b.head += d_breast; b.tail += d_breast

# 盆骨 + 腿链（腿 x≈±0.055, y≈-0.04, 脚尖 -Y）
for side, s in (("L",1),("R",-1)):
    hip   = Vector((s*0.055, -0.035, 0.42))
    knee  = Vector((s*0.055, -0.040, 0.24))
    ankle = Vector((s*0.050, -0.030, 0.05))
    p = eb[f"pelvis.{side}"]; p.head = eb["spine"].head.copy(); p.tail = p.head + Vector((s*0.055,-0.05,0.075))
    eb[f"thigh.{side}"].head = hip; eb[f"thigh.{side}"].tail = knee
    eb[f"shin.{side}"].head = knee; eb[f"shin.{side}"].tail = ankle
    f = eb[f"foot.{side}"]; f.head = ankle; f.tail = Vector((s*0.050, -0.085, 0.02))
    eb[f"toe.{side}"].head = f.tail; eb[f"toe.{side}"].tail = Vector((s*0.050, -0.125, 0.015))
    hl = eb[f"heel.02.{side}"]; hl.head = Vector((s*0.030, 0.03, 0.0)); hl.tail = Vector((s*0.070, 0.03, 0.0))

# 臂链（水平 ±X，z≈0.73；肩 x0.10 肘 x0.24 腕 x0.34 手尖 x0.39）
SHOULDER=Vector((0.10,-0.03,0.73)); ELBOW=Vector((0.24,-0.04,0.73)); WRIST=Vector((0.34,-0.04,0.73))
for side, s in (("L",1),("R",-1)):
    sho=eb[f"shoulder.{side}"]; sho.head=eb["spine.003"].tail.copy(); sho.tail=Vector((s*SHOULDER.x,SHOULDER.y,SHOULDER.z))
    ua=eb[f"upper_arm.{side}"]; ua.head=sho.tail; ua.tail=Vector((s*ELBOW.x,ELBOW.y,ELBOW.z))
    fa=eb[f"forearm.{side}"]; fa.head=ua.tail; fa.tail=Vector((s*WRIST.x,WRIST.y,WRIST.z))
    hd=eb[f"hand.{side}"]; hd.head=fa.tail; hd.tail=Vector((s*0.375,WRIST.y,WRIST.z))
    # 手指：mitten 短指，沿 +X(|s|) 排进 x0.34..0.40
    FING={"f_index":-0.012,"f_middle":-0.002,"f_ring":0.008,"f_pinky":0.018}
    for i,(fin,yy) in enumerate(FING.items(),start=1):
        pm=eb.get(f"palm.0{i}.{side}")
        if pm: pm.head=Vector((s*0.345,yy,0.730)); pm.tail=Vector((s*0.355,yy,0.730))
        prev=pm.tail if pm else Vector((s*0.355,yy,0.730))
        for seg,xt in ((1,0.372),(2,0.385),(3,0.396)):
            b=eb.get(f"{fin}.0{seg}.{side}")
            if b: b.head=prev; b.tail=Vector((s*xt,yy,0.730-0.001*seg)); prev=b.tail
    th={"thumb.01":(0.345,-0.024,0.722,0.356,-0.030,0.716),
        "thumb.02":(0.356,-0.030,0.716,0.366,-0.034,0.711),
        "thumb.03":(0.366,-0.034,0.711,0.374,-0.037,0.706)}
    for n,(x0,y0,z0,x1,y1,z1) in th.items():
        b=eb.get(f"{n}.{side}")
        if b: b.head=Vector((s*x0,y0,z0)); b.tail=Vector((s*x1,y1,z1))
bpy.ops.object.mode_set(mode="OBJECT")
arm.location.x = (co[:,0].min()+co[:,0].max())/2
bpy.context.view_layer.update()
step("metarig_fitted", scale=round(float(scale),4))

bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.rigify_generate()
rig = bpy.context.object; rig.name = "Congyu_Rig_V1"
bpy.ops.object.mode_set(mode="OBJECT")
step("rigify_generate", bones=len(rig.data.bones), deform=sum(1 for b in rig.data.bones if b.use_deform))

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO", keep_transform=True)
bpy.context.view_layer.update()
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
step("heat", unweighted=counts.count(0), max=max(counts), over4=sum(1 for c in counts if c>4))

# heat 漏掉的离散小岛 → 最近形变骨补权（同 fix_weights_v2 逻辑，内联）
existing={g.name for g in mesh.vertex_groups}
deform=[b for b in rig.data.bones if b.use_deform and b.name in existing]
segs=[(b.name, np.array(rig.matrix_world@b.head_local), np.array(rig.matrix_world@b.tail_local)) for b in deform]
names=[s[0] for s in segs]; H=np.array([s[1] for s in segs]); T=np.array([s[2] for s in segs])
co2=np.empty(len(mesh.data.vertices)*3); mesh.data.vertices.foreach_get("co",co2); co2=co2.reshape(-1,3)
mw=np.array(rig.matrix_world); cw=co2@mw[:3,:3].T+mw[:3,3]
unw=[i for i,v in enumerate(mesh.data.vertices) if not any(g.weight>0.001 for g in v.groups)]
assign={}
for i in unw:
    d=T-H; l2=(d*d).sum(axis=1); l2[l2==0]=1e-9
    tt=np.clip(((cw[i]-H)*d).sum(axis=1)/l2,0,1); proj=H+tt[:,None]*d
    dist=np.linalg.norm(proj-cw[i],axis=1); assign.setdefault(names[int(np.argmin(dist))],[]).append(i)
vg={n:(mesh.vertex_groups.get(n) or mesh.vertex_groups.new(name=n)) for n in assign}
for bn,idxs in assign.items(): vg[bn].add(idxs,1.0,"REPLACE")
counts=[sum(1 for g in v.groups if g.weight>0.001) for v in mesh.data.vertices]
step("fix_islands", fixed=len(unw), to=dict((k,len(v)) for k,v in assign.items()), unweighted_after=counts.count(0))

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
    export_skins=True, export_animations=False, export_def_bones=True,
    export_influence_nb=4, export_yup=True, export_apply=False)
step("export", glb_bytes=os.path.getsize(OUT_GLB))
with open(REPORT,"w",encoding="utf-8") as f: json.dump(log,f,ensure_ascii=False,indent=2)
print("CG_DONE", OUT_GLB, flush=True)
