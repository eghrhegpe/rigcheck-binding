# -*- coding: utf-8 -*-
"""bind_obj8k.py — 用 tripo 转换件（obj + 8K atlas）从零绑骨，产出可渲的绑定工程。

为什么要有这条：dist 里的 refit 网格是另一次生成的拓扑，UV 与这份 obj 不通用；
把 8K 图迁过去只能投影，岛缝/眼睛必糊（实测）。要原生贴图，就得让**这个 obj 自己**带骨架。

与 `绑定过程石山/rig_koharu_v2.py` 的区别：
  那版把小春 v2 的 landmark 写死（身高 1.1703 的模型）；本脚本改成**全部按实测比例推导**，
  换一个生成件（如身高 1.0 的 obj-8K）也能跑。

用法（blender 无头）：
  blender -b --factory-startup --python bind_obj8k.py -- \
      --obj <obj> --out-dir <工作目录> --tag koharu_obj8k [--tex <basecolor.jpg>] [--no-glb]

产出：
  <out-dir>/bind_<tag>.blend   焊好+绑好的工程（贴图已接线并 pack）
  <out-dir>/bind_<tag>.glb     DEF 骨、4 影响
  <out-dir>/bind_<tag>.json    全部 landmark 与体检读数

已知口径：
  - 姿态假设：导入后按「身高轴 = Y」检测，自动转到 Z 上、面朝 -Y、手臂沿 ±X；
  - face 表情子树一律删（单图生成件无五官几何，见 docs/500 第四节）；
  - 关节用「手臂 y 厚度剖面」定 x（袖筒鼓→前臂细→手），比按身高硬套准（docs/500 第三节）。
"""
import bpy
import bmesh
import json
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

RATIO = {  # 以身高为 1 的躯干/腿比例（源自 docs/500 小春 v2 实测，1.1703m 身高折算）
    "hip": 0.4016, "waist": 0.4785, "chest": 0.5640, "chest_hi": 0.6494,
    "neck_base": 0.7348, "neck_top": 0.7605,
    "knee": 0.2307, "ankle": 0.0513,
    "hip_x": 0.0427, "knee_x": 0.0444, "ankle_x": 0.0444,
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = {"glb": True, "tex": None, "split": False}
    i = 0
    while i < len(argv):
        k = argv[i]
        if k == "--obj":
            a["obj"] = argv[i + 1]; i += 2
        elif k == "--out-dir":
            a["out_dir"] = argv[i + 1]; i += 2
        elif k == "--tag":
            a["tag"] = argv[i + 1]; i += 2
        elif k == "--tex":
            a["tex"] = argv[i + 1]; i += 2
        elif k == "--weights-from":
            a["weights_from"] = argv[i + 1]; i += 2
        elif k == "--split":
            a["split"] = True; i += 1
        elif k == "--no-glb":
            a["glb"] = False; i += 1
        else:
            i += 1
    for r in ("obj", "out_dir", "tag"):
        if r not in a:
            raise SystemExit(f"缺参数 --{r.replace('_', '-')}")
    os.makedirs(a["out_dir"], exist_ok=True)
    return a


def log(msg):
    print(f"[B8K] {msg}", flush=True)


def import_and_canonicalize(path):
    """导入 → 合并 → 转到工程标准：Z 上、面朝 -Y、手臂沿 ±X，脚踩 z=0。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=path)
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    m = bpy.context.object
    m.name = "body"
    # obj 导入器会按自己的轴约定给对象加旋转（导出是 Z-up、导入按 Y-up），先烘进数据再说
    print(f"[B8K] 导入后 body.rot={[round(x,3) for x in m.rotation_euler]}", flush=True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    def data_co():
        arr = np.empty(len(m.data.vertices) * 3)
        m.data.vertices.foreach_get("co", arr)
        return arr.reshape(-1, 3)

    co = data_co()
    dims = co.max(axis=0) - co.min(axis=0)
    up = int(np.argmax(dims))
    log(f"导入 dims={np.round(dims, 4).tolist()} 身高轴={'XYZ'[up]}")
    # ① 身高轴 -> Z
    if up == 1:
        m.data.transform(Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4())
    elif up == 0:
        m.data.transform(Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_4x4())
    m.data.update()
    # ② 水平面里把「臂展轴」摆到 X（剩下的深度轴自然落在 Y）
    co = data_co()
    dx = co[:, 0].max() - co[:, 0].min()
    dy = co[:, 1].max() - co[:, 1].min()
    if dy > dx:
        m.data.transform(Matrix.Rotation(np.pi / 2, 4, "Z"))
        m.data.update()
        log("绕 Z 转 90°：臂展轴摆到 X")
    # ③ 朝向：脚（z 最低 6% 身高）在前后方向的伸出量 = 脚尖方向
    co = data_co()
    H0 = co[:, 2].max() - co[:, 2].min()
    feet = co[co[:, 2] < co[:, 2].min() + 0.06 * H0]
    y_lo, y_hi = float(feet[:, 1].min()), float(feet[:, 1].max())
    log(f"脚部 y 范围 [{y_lo:.3f}, {y_hi:.3f}]（伸出更大的一侧=脚尖）")
    if abs(y_hi) > abs(y_lo):
        m.data.transform(Matrix.Rotation(np.pi, 4, "Z"))
        m.data.update()
        log("脚尖在 +Y → 绕 Z 翻 180°（脸朝 -Y）")
    # ④ 落地 + 水平居中
    co = data_co()
    dxc = (co[:, 0].min() + co[:, 0].max()) / 2
    dyc = (co[:, 1].min() + co[:, 1].max()) / 2
    m.data.transform(Matrix.Translation((-dxc, -dyc, -co[:, 2].min())))
    m.data.update()
    co = data_co()
    log(f"规范化后 dims={np.round(co.max(axis=0) - co.min(axis=0), 4).tolist()} 脚底 z={co[:, 2].min():.4f}")

    # 焊 0.1mm（生成件常有重合顶点/碎块）+ 法线一致
    bpy.context.view_layer.objects.active = m
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    nv0 = len(m.data.vertices)
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    log(f"焊 0.1mm：顶点 {nv0} → {len(m.data.vertices)}")
    return m


def measure(m):
    co = np.empty(len(m.data.vertices) * 3)
    m.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    H = float(co[:, 2].max() - co[:, 2].min())
    info = {"height": round(H, 4),
            "arm_span": round(float(co[:, 0].max() - co[:, 0].min()), 4),
            "depth": round(float(co[:, 1].max() - co[:, 1].min()), 4),
            "verts": len(co)}

    # 手臂中轴高度 = 远端顶点（|x| > 0.8*半臂展）的 z 均值
    half = float(np.abs(co[:, 0]).max())
    far = co[np.abs(co[:, 0]) > 0.8 * half]
    arm_z = float(far[:, 2].mean())
    info["arm_axis_z"] = round(arm_z, 4)

    # 手臂 y 厚度沿 +X 的剖面：袖筒鼓 → 前臂细 → 手
    band = co[(np.abs(co[:, 2] - arm_z) < 0.03 * H / 1.17) & (co[:, 0] > 0)]
    prof = []
    for x0 in np.arange(0.0, half, 0.01 * H / 1.17):
        sel = band[np.abs(band[:, 0] - x0) < 0.006 * H / 1.17]
        if len(sel) >= 4:
            prof.append([round(float(x0), 4), round(float(np.ptp(sel[:, 1])), 4)])
    info["arm_profile"] = prof
    thick = [p[1] for p in prof]
    xs = [p[0] for p in prof]
    shoulder_x = elbow_x = wrist_x = None
    if thick:
        tmax = max(thick)
        # 腋点：厚度从躯干宽平台首次掉到 0.55*tmax 以下（袖筒与躯干之间的窄缝）
        armpit = None
        for i in range(1, len(thick)):
            if thick[i] < 0.55 * tmax:
                armpit = xs[i]
                break
        if armpit is not None:
            shoulder_x = round(armpit + 0.02 * H, 4)      # 肩关节落在袖筒鼓包内
            # 肘：袖筒钟形之后厚度首次掉到 0.45*tmax 以下（前臂细段起点）
            for i, x in enumerate(xs):
                if x > shoulder_x + 0.08 * H and thick[i] < 0.45 * tmax:
                    elbow_x = x
                    break
            if elbow_x:
                fmin = min(t for x, t in zip(xs, thick) if elbow_x <= x <= elbow_x + 0.12 * H)
                # 腕：手部（手套/手）厚度回升到前臂最细的 1.5 倍
                for i, x in enumerate(xs):
                    if x > elbow_x + 0.04 * H and thick[i] > 1.5 * fmin:
                        wrist_x = x
                        break
            if not elbow_x:
                elbow_x = round(0.45 * half, 4)
            if not wrist_x:
                wrist_x = round(0.75 * half, 4)
    info["shoulder_x"] = shoulder_x
    info["elbow_x"] = elbow_x
    info["wrist_x"] = wrist_x
    info["hand_tip_x"] = round(half, 4)

    # 颈：0.70H~0.82H 里 x 宽度最窄处
    zs = np.arange(0.70 * H, 0.82 * H, 0.01 * H)
    widths = []
    for z0 in zs:
        sel = co[np.abs(co[:, 2] - z0) < 0.005 * H]
        widths.append(float(np.ptp(sel[:, 0])) if len(sel) > 10 else 1.0)
    info["neck_z"] = round(float(zs[int(np.argmin(widths))]), 4) if widths else round(0.735 * H, 4)

    # 腿：0.28H~0.40H 内两腿内缘 → 膝内侧 x；踝 = 0.08H 处腿中心
    for tag, zc in (("knee", 0.25), ("ankle", 0.08)):
        sel = co[np.abs(co[:, 2] - zc * H) < 0.01 * H]
        if len(sel):
            left = sel[sel[:, 0] > 0]
            if len(left):
                info[f"{tag}_x"] = round(float(np.abs(left[:, 0]).mean()), 4)
    info["legs_ok"] = "knee_x" in info
    info["knee_z"] = round(0.2307 * H / 0.9995, 4)   # 与 RATIO["knee"] 同口径，按身高折算
    log(f"测量 H={info['height']} 肩x={shoulder_x} 肘x={elbow_x} 腕x={wrist_x} 颈z={info['neck_z']}")
    return co, info


def build_metarig(m, H, info):
    bpy.ops.preferences.addon_enable(module="rigify")
    bpy.ops.object.armature_human_metarig_add()
    arm = bpy.context.object
    arm.name = "Metarig"
    scale = H / max(b.tail_local.z for b in arm.data.bones)
    arm.scale = (scale,) * 3
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    arm.location = (0, 0, 0)
    bpy.context.view_layer.update()

    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones

    def subtree(root_name):
        out, stack = [], [eb[root_name]]
        while stack:
            b = stack.pop()
            for c in b.children:
                if c not in out:
                    out.append(c)
                    stack.append(c)
        return out

    face_tree = subtree("spine.006")     # 单图卡通头无五官几何 → 删表情骨

    def z(name):
        return RATIO[name] * H

    spine_chain = [("spine", z("hip"), z("waist")),
                   ("spine.001", z("waist"), z("chest")),
                   ("spine.002", z("chest"), z("chest_hi")),
                   ("spine.003", z("chest_hi"), z("neck_base"))]
    for n, z0, z1 in spine_chain:
        b = eb[n]
        b.head.z, b.tail.z = z0, z1
    eb["spine.004"].head = eb["spine.003"].tail.copy()
    eb["spine.004"].tail.z = z("neck_top") + 0.02 * H
    eb["spine.005"].head = eb["spine.004"].tail.copy()
    eb["spine.005"].tail.z = z("neck_top") + 0.045 * H
    eb["spine.006"].head = eb["spine.005"].tail.copy()
    eb["spine.006"].tail.z = H
    for b in face_tree:
        eb.remove(b)

    # 腿链（x 用实测，y 走中点）
    for side, s in (("L", 1), ("R", -1)):
        hipx = info.get("knee_x", RATIO["hip_x"] * H) * 0.96
        kneex = info.get("knee_x", RATIO["knee_x"] * H)
        ankx = info.get("ankle_x", RATIO["ankle_x"] * H)
        p = eb[f"pelvis.{side}"]
        p.head = eb["spine"].head.copy()
        p.tail = p.head + Vector((s * 0.056 * H, -0.05 * H, 0.072 * H))
        t = eb[f"thigh.{side}"]
        t.head = Vector((s * hipx, 0.010 * H, z("hip")))
        t.tail = Vector((s * kneex, -0.004 * H, z("knee")))
        sh = eb[f"shin.{side}"]
        sh.head = t.tail
        sh.tail = Vector((s * ankx, 0.010 * H, z("ankle")))
        f = eb[f"foot.{side}"]
        f.head = sh.tail
        f.tail = Vector((s * ankx, -0.043 * H, 0.017 * H))
        toe = eb[f"toe.{side}"]
        toe.head = f.tail
        toe.tail = Vector((s * ankx, -0.081 * H, 0.015 * H))
        hl = eb[f"heel.02.{side}"]
        hl.head = Vector((s * 0.027 * H, 0.036 * H, 0.0))
        hl.tail = Vector((s * 0.062 * H, 0.036 * H, 0.0))

    # 臂链（x 全用剖面实测）
    sx = info.get("shoulder_x") or 0.30 * H
    ex = info.get("elbow_x") or 0.55 * sx
    wx = info.get("wrist_x") or 0.85 * sx
    tip = info.get("hand_tip_x") or sx
    az = info["arm_axis_z"]
    for side, s in (("L", 1), ("R", -1)):
        sho = eb[f"shoulder.{side}"]
        sho.head = eb["spine.003"].tail.copy()
        sho.tail = Vector((s * sx * 0.8, -0.008 * H, az + 0.01 * H))
        ua = eb[f"upper_arm.{side}"]
        ua.head = sho.tail
        ua.tail = Vector((s * ex, -0.005 * H, az))
        fa = eb[f"forearm.{side}"]
        fa.head = ua.tail
        fa.tail = Vector((s * wx, -0.005 * H, az))
        hd = eb[f"hand.{side}"]
        hd.head = fa.tail
        hd.tail = Vector((s * tip * 0.98, -0.005 * H, az))
        # 手指链摆进手部（多为装饰，无指几何时不驱动顶点）
        fy = {"f_index": -0.010, "f_middle": -0.001, "f_ring": 0.008, "f_pinky": 0.017}
        for i, (fin, y) in enumerate(fy.items(), start=1):
            yy = y * H / 1.17
            pm = eb.get(f"palm.0{i}.{side}")
            if pm:
                pm.head = Vector((s * wx * 1.02, yy, az))
                pm.tail = Vector((s * wx * 1.05, yy, az))
            prev = pm.tail if pm else Vector((s * wx * 1.05, yy, az))
            for seg in (1, 2, 3):
                b = eb.get(f"{fin}.0{seg}.{side}")
                if b:
                    b.head = prev
                    b.tail = prev + Vector((s * 0.013 * H, 0, 0))
                    prev = b.tail
        th = eb.get(f"thumb.01.{side}")
        if th:
            th.head = Vector((s * wx * 1.01, -0.019 * H / 1.17, az - 0.008 * H))
            th.tail = Vector((s * wx * 1.08, -0.026 * H / 1.17, az - 0.012 * H))
            for seg in (2, 3):
                b = eb.get(f"thumb.0{seg}.{side}")
                if b:
                    b.head = prev_b if seg > 2 else eb[f"thumb.01.{side}"].tail
                    b.tail = b.head + Vector((s * 0.009 * H, -0.002 * H, -0.003 * H))
                    prev_b = b.tail
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    log(f"metarig 摆位完成 scale={scale:.4f}")
    return arm


def generate_and_skin(m, arm, info):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.rigify_generate()
    rig = bpy.context.object
    rig.name = "Rig"
    bpy.ops.object.mode_set(mode="OBJECT")
    deform = sum(1 for b in rig.data.bones if b.use_deform)
    log(f"rigify 生成：骨 {len(rig.data.bones)}，deform {deform}")

    bpy.ops.object.select_all(action="DESELECT")
    m.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    print(f"[B8K] 父化前 body.rot={[round(x,3) for x in m.rotation_euler]} rigid.rot={[round(x,3) for x in rig.rotation_euler]}", flush=True)
    bpy.ops.object.parent_set(type="ARMATURE_AUTO", keep_transform=True)
    print(f"[B8K] 父化后 body.rot={[round(x,3) for x in m.rotation_euler]}", flush=True)
    bpy.context.view_layer.update()
    # 手指/palm 骨在这个「连指手套」拓扑上没有对应几何 → 关掉形变，免得把手指拉成丝
    kill_prefix = ("DEF-f_", "DEF-thumb", "DEF-palm")
    for b in rig.data.bones:
        if b.name.startswith(kill_prefix):
            b.use_deform = False
    removed = 0
    for vg in list(m.vertex_groups):
        if vg.name.startswith(kill_prefix):
            m.vertex_groups.remove(vg)
            removed += 1
    # 兜底：ARMATURE_AUTO 对孤立小件常常一个权重都不给 → 就近挂到最近 DEF 骨段
    def deform_segments():
        segs = []
        for b in rig.data.bones:
            if not b.use_deform:
                continue
            segs.append((b.name, b.head_local.copy(), b.tail_local.copy()))
        return segs
    segs = deform_segments()
    unweighted_idx = [v.index for v in m.data.vertices
                      if sum(1 for g in v.groups if g.weight > 0.001) == 0]
    if unweighted_idx and segs:
        groups = {g.index: g.name for g in m.vertex_groups}
        name2idx = {g.name: g.index for g in m.vertex_groups}
        for idx in unweighted_idx:
            p = m.data.vertices[idx].co
            best, bd = None, 1e9
            for name, h, t in segs:
                ab = t - h
                L2 = ab.length_squared or 1e-9
                u = max(0.0, min(1.0, (p - h).dot(ab) / L2))
                d = (p - (h + ab * u)).length
                if d < bd:
                    bd, best = d, name
            if best:
                g = m.vertex_groups.get(best) or m.vertex_groups.new(name=best)
                g.add([idx], 1.0, "REPLACE")
        print(f"[B8K] 兜底补权重：{len(unweighted_idx)} 个孤立顶点挂到最近骨", flush=True)

    # 头部区独立件（双马尾/发饰/耳）全部刚性挂到 head 骨，避免被手臂骨拉走
    H_ = max(v.co.z for v in m.data.vertices)
    head_bone = next((b.name for b in rig.data.bones if b.name == "DEF-spine.006"), None)
    if head_bone:
        hg = m.vertex_groups.get(head_bone) or m.vertex_groups.new(name=head_bone)
        # 连通块划分（只按顶点邻接，比 bmesh 快且够用）
        adj = {i: set() for i in range(len(m.data.vertices))}
        for e in m.data.edges:
            a, b = e.vertices
            adj[a].add(b); adj[b].add(a)
        seen = set(); islands = []
        for v0 in range(len(m.data.vertices)):
            if v0 in seen:
                continue
            stack = [v0]; comp = []
            seen.add(v0)
            while stack:
                x = stack.pop(); comp.append(x)
                for y in adj[x]:
                    if y not in seen:
                        seen.add(y); stack.append(y)
            islands.append(comp)
        # 分区刚性规则：这些件本身是硬壳（发束/手/鞋），热权重会把它们拉成丝
        wrist = info.get("wrist_x") or 0.8 * max(abs(v.co.x) for v in m.data.vertices)
        def vg_get(name):
            return m.vertex_groups.get(name) or m.vertex_groups.new(name=name)
        def rigid_to(comp, bone):
            for vg in m.vertex_groups:
                if vg.name != bone:
                    vg.remove(comp)
            vg_get(bone).add(comp, 1.0, "REPLACE")

        rigid = 0
        n_hair = n_hand = n_foot = 0
        for comp in islands:
            zs = [m.data.vertices[i].co.z for i in comp]
            xs = [m.data.vertices[i].co.x for i in comp]
            if min(zs) > 0.78 * H_ or (max(zs) > 0.85 * H_ and (sum(zs) / len(zs)) > 0.5 * H_):
                rigid_to(comp, head_bone); rigid += len(comp); n_hair += 1
            elif min(abs(x) for x in xs) > wrist * 0.95:
                side = "L" if sum(xs) > 0 else "R"
                rigid_to(comp, f"DEF-hand.{side}"); rigid += len(comp); n_hand += 1
            elif max(zs) < 0.12 * H_:
                side = "L" if sum(xs) > 0 else "R"
                rigid_to(comp, f"DEF-foot.{side}"); rigid += len(comp); n_foot += 1
        log(f"分区刚性：头 {n_hair} 件 / 手 {n_hand} 件 / 脚 {n_foot} 件，共 {rigid} 顶点")
        log(f"头部刚性挂载：{rigid} 顶点（{sum(1 for c in islands if min(m.data.vertices[i].co.z for i in c) > 0.78*H_)} 个独立件）")

    # 限 4 影响 + 归一化
    bpy.context.view_layer.objects.active = m
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    counts = [sum(1 for g in v.groups if g.weight > 0.001) for v in m.data.vertices]
    stats = {"unweighted": counts.count(0), "max_influences": max(counts),
             "over4": sum(1 for c in counts if c > 4),
             "finger_groups_removed": removed}
    log(f"权重：{stats}")
    return rig, deform, stats


def transfer_weights(m, src_blend):
    """从已调好的旧网格按同名 DEF 组迁移权重（两网格同角色，形状差 ~11mm）。"""
    import numpy as _np
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(src_blend, link=False) as (data_from, data_to):
        cand = [n for n in data_from.objects if n.startswith("Koharu_")]
        if not cand:
            raise SystemExit(f"{src_blend} 里没有 Koharu_* 对象")
        data_to.objects = cand          # 全拿，再挑网格
    donor = next((o for o in data_to.objects if o and o.type == "MESH"), None)
    if donor is None:
        raise SystemExit("没挑到网格供体")
    bpy.context.scene.collection.objects.link(donor)

    def bounds(ob):
        cs = [_np.array([(ob.matrix_world @ v.co)[i] for v in ob.data.vertices]) for i in range(3)]
        return [(float(c.min()), float(c.max())) for c in cs]

    db, mb = bounds(donor), bounds(m)
    dH = db[2][1] - db[2][0]
    mH = mb[2][1] - mb[2][0]
    sc = mH / dH
    donor.scale = (sc,) * 3
    bpy.context.view_layer.update()
    db = bounds(donor)
    dx = (mb[0][0] + mb[0][1]) / 2 - (db[0][0] + db[0][1]) / 2
    dy = (mb[1][0] + mb[1][1]) / 2 - (db[1][0] + db[1][1]) / 2
    dz = mb[2][0] - db[2][0]
    donor.location = (donor.location.x + dx, donor.location.y + dy, donor.location.z + dz)
    bpy.context.view_layer.update()
    log(f"donor {donor.name} 对齐：scale={sc:.4f} dx={dx:.4f} dy={dy:.4f} dz={dz:.4f}")

    # 手写最近表面插值（DataTransfer 修饰器按层序匹配组，这里必须按组名）
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    dm = donor.matrix_world
    dv = [dm @ v.co for v in donor.data.vertices]
    dp = [tuple(p.vertices) for p in donor.data.polygons]
    bvh = BVHTree.FromPolygons(dv, dp)
    gname = {g.index: g.name for g in donor.vertex_groups}
    dw = [{gname[g.group]: g.weight for g in v.groups if g.weight > 1e-4}
          for v in donor.data.vertices]

    for g in donor.vertex_groups:
        if m.vertex_groups.get(g.name) is None:
            m.vertex_groups.new(name=g.name)
    tgt = {g.name: g for g in m.vertex_groups}

    acc = {n: [] for n in tgt}
    hit = 0
    for vi, v in enumerate(m.data.vertices):
        p = v.co
        loc, nor, fidx, dist = bvh.find_nearest(p)
        if loc is None:
            continue
        hit += 1
        poly = dp[fidx]
        if len(poly) == 3:
            A, B, C = dv[poly[0]], dv[poly[1]], dv[poly[2]]
            bary = barycentric_transform(loc, A, B, C, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
            idxs = poly
            ws = (bary.x, bary.y, bary.z)
        else:  # 四边形：按最近顶点距离加权，够用
            ds = [(loc - dv[i]).length for i in poly]
            inv = [1.0 / (d + 1e-6) for d in ds]
            tot = sum(inv)
            idxs = poly
            ws = tuple(x / tot for x in inv)
        for i, w in zip(idxs, ws):
            if w <= 1e-4:
                continue
            for name, wt in dw[i].items():
                val = wt * w
                if val > 1e-4:
                    acc[name].append((vi, val))
    for name, pairs in acc.items():
        g = tgt[name]
        # 同一顶点多次投到同一组要累加
        per = {}
        for vi, w in pairs:
            per[vi] = per.get(vi, 0.0) + w
        for vi, w in per.items():
            g.add([vi], min(w, 1.0), "REPLACE")
    log(f"权重迁移完成：{hit}/{len(m.data.vertices)} 顶点命中，组 {len(m.vertex_groups)}")

    # 供体必须彻底清掉：留着会和本体 z-fighting，渲出一身「花斑」（踩过）
    gone = 0
    for o in list(bpy.data.objects):
        if o.name.startswith("Koharu_"):
            bpy.data.objects.remove(o, do_unlink=True); gone += 1
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    log(f"清理供体对象：{gone} 个")

    # 手指/palm 组并回 hand（骨架里这些骨不参与形变）
    hand_idx = {}
    for side in ("L", "R"):
        g = m.vertex_groups.get(f"DEF-hand.{side}")
        if g:
            hand_idx[side] = g.index
    moved = 0
    for vg in list(m.vertex_groups):
        nm = vg.name
        if nm.startswith(("DEF-f_", "DEF-thumb", "DEF-palm")):
            side = nm[-1]
            hi = hand_idx.get(side)
            if hi is not None:
                for v in m.data.vertices:
                    for g in v.groups:
                        if g.group == vg.index and g.weight > 0:
                            m.vertex_groups[hi].add([v.index], g.weight, "ADD")
                            moved += 1
            m.vertex_groups.remove(vg)
    log(f"手指组并回 hand：{moved} 条权重记录")


def islands_of(m):
    """连通块划分（按边）。返回 [[顶点下标...], ...]。"""
    n = len(m.data.vertices)
    adj = {i: set() for i in range(n)}
    for e in m.data.edges:
        a, b = e.vertices
        adj[a].add(b); adj[b].add(a)
    seen, out = set(), []
    for v0 in range(n):
        if v0 in seen:
            continue
        st, comp = [v0], []
        seen.add(v0)
        while st:
            x = st.pop(); comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y); st.append(y)
        out.append(comp)
    return out


def strip_side_bleed(m, info, margin=0.02):
    """清掉左右串权重：|x| > margin·H 的顶点不许带对侧 .L/.R 组。

    跨对称供体做最近表面迁移时，靠近中线的脚/腿会把左右两只骨一起拉上，
    抬一只脚就被撕成两半。这里按顶点 x 符号硬切，再归一化。
    """
    import re
    side_re = {"R": re.compile(r"\.R(\.\d+)?$"), "L": re.compile(r"\.L(\.\d+)?$")}
    H = info["height"]
    thr = margin * H
    stripped = 0
    for v in m.data.vertices:
        if abs(v.co.x) <= thr:
            continue
        bad = "R" if v.co.x > 0 else "L"
        kill = [g.group for g in v.groups if side_re[bad].search(m.vertex_groups[g.group].name)]
        if not kill:
            continue
        witness = max(kill, key=lambda gi: next(g.weight for g in v.groups if g.group == gi))
        wmax = next(g.weight for g in v.groups if g.group == witness)
        for gi in kill:
            m.vertex_groups[gi].remove([v.index])
        tot = sum(g.weight for g in v.groups)
        if tot > 1e-6:
            for g in v.groups:
                m.vertex_groups[g.group].add([v.index], g.weight / tot, "REPLACE")
        else:
            # 整点都挂在错侧：换成同名对侧骨，别留无权重顶点
            name = m.vertex_groups[witness].name
            if side_re["R"].search(name):
                swap = side_re["R"].sub(".L" + (name[name.index(".R") + 2:]), name)
            elif side_re["L"].search(name):
                swap = side_re["L"].sub(".R" + (name[name.index(".L") + 2:]), name)
            else:
                swap = name
            vg = m.vertex_groups.get(swap) or m.vertex_groups.new(name=swap)
            vg.add([v.index], wmax, "REPLACE")
        stripped += 1
    log(f"左右串权重清理：{stripped} 顶点")


def leg_chain_weights(m, info, rig):
    """腿按骨链 z 分段重算（thigh → thigh.001 → shin → shin.001 → foot → toe）。

    供体网格的大腿被和服盖住，那一段皮肤拿到的多是躯干骨权重（实测 z=0.44 处
    spine 占 38%），抬腿时上半段拖在后面，膝上折出一道硬台阶。
    这里按本骨架实际骨段中心做线性过渡，并把作用域限制在「腿圆柱」内，
    避免把裙摆（同一连通块）也拉进腿链。
    """
    H = info["height"]
    leg_x = info.get("knee_x") or 0.073 * H
    radius = 0.055 * H

    def chain(side):
        names = [f"DEF-thigh.{side}", f"DEF-thigh.{side}.001", f"DEF-shin.{side}",
                 f"DEF-shin.{side}.001", f"DEF-foot.{side}", f"DEF-toe.{side}"]
        out = []
        for nm in names:
            b = rig.data.bones.get(nm)
            if b:
                out.append((nm, 0.5 * (b.head_local.z + b.tail_local.z)))
        return out

    chains = {s: chain(s) for s in ("L", "R")}
    pelvis = [("DEF-pelvis.L", 0.437), ("DEF-pelvis.R", 0.437)]
    touched = {}
    for v in m.data.vertices:
        x, y, z = v.co
        if z > 0.50 * H or abs(x) < 0.012 * H:
            continue
        side = "L" if x > 0 else "R"
        if abs(abs(x) - leg_x) > radius:
            continue
        pts = chains[side]
        if not pts or z > pts[0][1] + 0.06 * H:
            continue
        # 找相邻两段中心
        if z >= pts[0][1]:
            # 髋部：thigh 与 pelvis 过渡
            t = min(1.0, (z - pts[0][1]) / (0.05 * H))
            pairs = [(pts[0][0], 1 - t), ("DEF-pelvis.%s" % side, t * 0.8), ("DEF-spine", t * 0.2)]
        elif z <= pts[-1][1]:
            pairs = [(pts[-1][0], 1.0)]
        else:
            pairs = None
            for i in range(len(pts) - 1):
                z0, z1 = pts[i][1], pts[i + 1][1]
                if z1 <= z <= z0:
                    t = (z0 - z) / max(z0 - z1, 1e-6)
                    pairs = [(pts[i][0], 1 - t), (pts[i + 1][0], t)]
                    break
            if pairs is None:
                pairs = [(pts[-1][0], 1.0)]
        for g in list(m.vertex_groups):
            g.remove([v.index])
        for name, w in pairs:
            if w > 1e-4:
                vg = m.vertex_groups.get(name) or m.vertex_groups.new(name=name)
                vg.add([v.index], w, "REPLACE")
        touched[side] = touched.get(side, 0) + 1
    log(f"腿链重算：L {touched.get('L', 0)} / R {touched.get('R', 0)} 顶点")


def glue_accessories_to_body(m, info, small_max=700):
    """小配件（凉鞋、蝴蝶结、袖口花边）就近抄本体皮肤权重，而不是整件刚挂。

    整件刚挂会让鞋带跟着脚掌转、与跟小腿转的脚踝皮肤脱开；
    改成「每个顶点就近取本体最近顶点的权重」，鞋带自然跟着脚踝、鞋底跟着脚掌。
    """
    from mathutils.kdtree import KDTree
    isl = islands_of(m)
    big = [c for c in isl if len(c) >= small_max]
    if not big:
        log("就近抄权重：没找到本体岛，跳过")
        return
    donor_idx = [i for c in big for i in c]
    kd = KDTree(len(donor_idx))
    for k, vi in enumerate(donor_idx):
        kd.insert(m.data.vertices[vi].co, k)
    kd.balance()

    donor_w = {}
    for vi in donor_idx:
        donor_w[vi] = [(m.vertex_groups[g.group].name, g.weight)
                       for g in m.data.vertices[vi].groups if g.weight > 1e-4]

    glued = 0
    nverts = 0
    for comp in isl:
        if len(comp) >= small_max:
            continue
        # 构 KD 时排除自身岛：本体岛都更大，直接取最近本体顶点即可
        for vi in comp:
            co = m.data.vertices[vi].co
            _, k, _ = kd.find(co)
            src = donor_idx[k]
            for g in list(m.vertex_groups):
                g.remove([vi])
            for name, w in donor_w[src]:
                vg = m.vertex_groups.get(name) or m.vertex_groups.new(name=name)
                vg.add([vi], w, "REPLACE")
            nverts += 1
        glued += 1
    log(f"配件就近抄权重：{glued} 个岛 / {nverts} 顶点")


def arm_chain_weights(m, info, rig):
    """臂链按 x 分段重算权重（供体的臂几乎没权重：forearm 族 0，迁过来等于没绑）。

    分段：肩(shoulder_x) → 肘(elbow_x) → 腕(wrist_x) → 指尖；关节处 ±2cm 线性过渡。
    头部/头发件（岛内最高点 > 0.85H）不参与，避免把发束挂到手臂上。
    """
    H = info["height"]
    sx = info.get("shoulder_x") or 0.30 * H
    ex = info.get("elbow_x") or 0.55 * sx
    wx = info.get("wrist_x") or 0.85 * sx
    az = info["arm_axis_z"]

    # 岛划分，找出「头部件」
    n = len(m.data.vertices)
    adj = {i: set() for i in range(n)}
    for e in m.data.edges:
        a, b = e.vertices
        adj[a].add(b); adj[b].add(a)
    seen, islands = set(), []
    for v0 in range(n):
        if v0 in seen:
            continue
        stack, comp = [v0], []
        seen.add(v0)
        while stack:
            x = stack.pop(); comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y); stack.append(y)
        islands.append(comp)
    head_verts = set()
    for comp in islands:
        if max(m.data.vertices[i].co.z for i in comp) > 0.85 * H:
            head_verts.update(comp)

    def vg(nm):
        return m.vertex_groups.get(nm) or m.vertex_groups.new(name=nm)

    fuse = 0.02 * H
    touched = 0
    for v in m.data.vertices:
        p = v.co
        if v.index in head_verts:
            continue
        if abs(p.z - az) > 0.09 * H:
            continue
        x = abs(p.x)
        if x < sx * 0.92:
            continue
        side = "L" if p.x > 0 else "R"
        # 分段：returns [(bone, weight)]
        if x < sx + fuse:
            t = (x - (sx - fuse)) / (2 * fuse)
            t = min(max(t, 0.0), 1.0)
            pairs = [(f"DEF-shoulder.{side}", 1 - t), (f"DEF-upper_arm.{side}", t)]
        elif x < ex - fuse:
            pairs = [(f"DEF-upper_arm.{side}", 1.0)]
        elif x < ex + fuse:
            t = (x - (ex - fuse)) / (2 * fuse)
            pairs = [(f"DEF-upper_arm.{side}", 1 - t), (f"DEF-forearm.{side}", t)]
        elif x < wx - fuse:
            pairs = [(f"DEF-forearm.{side}", 1.0)]
        elif x < wx + fuse:
            t = (x - (wx - fuse)) / (2 * fuse)
            pairs = [(f"DEF-forearm.{side}", 1 - t), (f"DEF-hand.{side}", t)]
        else:
            pairs = [(f"DEF-hand.{side}", 1.0)]
        for g in m.vertex_groups:
            g.remove([v.index])
        for name, w in pairs:
            if w > 1e-4:
                vg(name).add([v.index], w, "REPLACE")
        touched += 1
    log(f"臂链重算：{touched} 顶点（肩 {sx:.3f} 肘 {ex:.3f} 腕 {wx:.3f}）")


def attach_texture(m, tex):
    if not tex or not os.path.exists(tex):
        return None
    img = bpy.data.images.load(tex, check_existing=False)
    mat = m.data.materials[0] if m.data.materials else bpy.data.materials.new("body_mat")
    if not m.data.materials:
        m.data.materials.append(mat)
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    node = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    if node is None:
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = (-420, 260)
    node.image = img
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            for l in list(n.inputs["Base Color"].links):
                nt.links.remove(l)
            nt.links.new(node.outputs["Color"], n.inputs["Base Color"])
            n.inputs["Metallic"].default_value = 0.0
            n.inputs["Roughness"].default_value = 0.62
            for l in list(n.inputs["Normal"].links):
                nt.links.remove(l)
    img.pack()
    log(f"贴图接入并 pack：{os.path.basename(tex)} {tuple(img.size)}")
    return img


PART_LABEL = {
    "body": "躯干与腿", "skirt": "裙摆外层", "kimono": "和服上身", "kimono_top": "和服领口与胸襟",
    "obi_bow": "腰带蝴蝶结", "obi_band": "腰带", "arm": "手臂与袖（含手）",
    "hair_tail": "马尾", "hair_bun": "丸子发髻", "hair_cap": "头顶与后发", "neck_head": "颈与头",
    "face": "面部", "face_line": "五官细件", "face_detail": "五官小件",
    "sleeve_trim": "袖口花边", "shoe": "凉鞋", "detail": "细节件", "panel": "衣片",
}


def _part_slug(d):
    """按几何 + 主导骨给连通块起语义名。d 为 bbox/质心/主导骨统计。"""
    v, z0, z1, zh = d["v"], d["z0"], d["z1"], d["z1"] - d["z0"]
    cx, cy = d["cx"], d["cy"]
    side = "L" if cx > 0 else "R"
    both = d["x0"] < -0.03 and d["x1"] > 0.03
    span = max(abs(d["x0"] - cx), abs(d["x1"] - cx))

    if z1 < 0.09:
        return "shoe", f"shoe_{side}"
    if z1 > 0.93 and abs(cx) > 0.04 and v > 400:
        return "hair_bun", f"hair_bun_{side}"
    if z0 > 0.80 or (z0 > 0.75 and z1 > 0.97):
        if v >= 1000 and d["y1"] < -0.005:
            return "face", "face"
        if v >= 1000:
            return "neck_head", "neck_head"
        if v >= 400:
            return "hair_cap", "hair_cap"
        if zh < 0.03 and d["y1"] < -0.03:
            return "face_line", "face_line"
        if cy < -0.02 and v >= 90:
            return "face_detail", "face_detail"
        return "detail", ("detail" if abs(cx) < 0.01 else f"detail_{side}")
    if zh < 0.05 and 0.74 < d["cz"] < 0.80 and abs(cx) > 0.05:
        return "sleeve_trim", f"sleeve_trim_{side}"
    if not both and span > 0.15:
        return "arm", f"arm_{side}"
    if not both and zh > 0.25 and z0 > 0.55:
        return "hair_tail", f"hair_tail_{side}"
    if both:
        if z0 < 0.10:
            return "body", "body"
        if zh < 0.03 and 0.64 < d["cz"] < 0.70:
            return "obi_band", "obi_band"        # 腰带本体（细薄环带）
        if z1 > 0.62 and z0 > 0.40:
            return "kimono", "kimono"          # 和服上身（含前襟、腰带区）
        if z0 > 0.60:
            return "kimono_top", "kimono_top"
        if 0.38 < z0 <= 0.55:
            return "skirt", "skirt"
        return "panel", "panel"
    # 腰带结：中线附近、腰高、前后凸出（前结/后结）
    if abs(cx) < 0.06 and 0.60 < d["cz"] < 0.72 and (d["y1"] < -0.02 or d["y0"] > 0.015):
        return "obi_bow", "obi_bow"
    return "detail", f"detail_{side}"


def _part_stats(m, comp):
    co = [m.data.vertices[i].co for i in comp]
    xs = [c.x for c in co]; ys = [c.y for c in co]; zs = [c.z for c in co]
    agg = {}
    for i in comp:
        for g in m.data.vertices[i].groups:
            nm = m.vertex_groups[g.group].name
            agg[nm] = agg.get(nm, 0) + g.weight
    dom = max(agg, key=agg.get) if agg else "unweighted"
    return dict(v=len(comp), x0=min(xs), x1=max(xs), y0=min(ys), y1=max(ys),
                z0=min(zs), z1=max(zs), cx=sum(xs) / len(xs), cy=sum(ys) / len(ys),
                cz=sum(zs) / len(zs), dom=dom)


def split_into_parts(m, rig, tag, out_dir):
    """按连通块拆成独立对象（保留拆件形态），并按语义命名。

    每件保留同名顶点组 + 骨架修改器；名字形如 `hair_tail_L`、`shoe_R_02`，
    重名自动加两位序号，语义分组与中文标签写进 json。
    """
    scene = bpy.context.scene
    # 先按几何算好每件的语义名（顶点数从大到小，决定序号顺序）
    stats = []
    for comp in islands_of(m):
        d = _part_stats(m, comp)
        grp, slug = _part_slug(d)
        stats.append((comp, d, grp, slug))
    stats.sort(key=lambda t: -t[1]["v"])
    seen = {}
    names = {}
    for comp, d, grp, slug in stats:
        seen[slug] = seen.get(slug, 0) + 1
        idx = seen[slug]
        total = sum(1 for t in stats if t[3] == slug)
        names[tuple(sorted(comp))] = (slug if total == 1 else f"{slug}_{idx:02d}")

    src_name = m.name
    m.name = f"{tag}_src"          # 让拆出来的件能拿到干净名字，不会变成 body.001
    bpy.ops.object.select_all(action="DESELECT")
    m.select_set(True)
    bpy.context.view_layer.objects.active = m
    bpy.ops.object.duplicate()
    split = bpy.context.object
    split.name = f"{tag}_split"
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")

    parts = [o for o in scene.objects if o.type == "MESH" and o.name.startswith(f"{tag}_split")]
    used = set()
    records = []
    for o in parts:
        key = None
        for comp, d, grp, slug in stats:
            sig = tuple(sorted(comp))
            if sig in used:
                continue
            # 用顶点数与包围盒质心匹配（拆件后索引重排，按几何就近匹配）
            oco = [v.co for v in o.data.vertices]
            if len(oco) != d["v"]:
                continue
            ocx = sum(c.x for c in oco) / len(oco)
            ocz = sum(c.z for c in oco) / len(oco)
            if abs(ocx - d["cx"]) < 1e-3 and abs(ocz - d["cz"]) < 1e-3:
                key = sig
                break
        if key:
            used.add(key)
            nm = names[key]
            grp = next(t[2] for t in stats if tuple(sorted(t[0])) == key)
        else:
            nm, grp = f"part_{len(records):02d}", "detail"
        o.name = nm
        o.data.name = nm
        records.append({"name": nm, "group": grp, "label": PART_LABEL.get(grp, grp),
                        "verts": len(o.data.vertices)})

    for o in parts:
        if not any(md.type == "ARMATURE" for md in o.modifiers):
            md = o.modifiers.new("Armature", "ARMATURE")
            md.object = rig
        o.parent = rig
        o.matrix_parent_inverse = rig.matrix_world.inverted()

    # 拆件工程里不留原始整网格（否则与 53 件完全重叠，渲染会花斑）
    bpy.data.objects.remove(m, do_unlink=True)

    groups = {}
    for r in records:
        groups.setdefault(r["group"], 0)
        groups[r["group"]] += 1
    log(f"拆件：{len(parts)} 个对象，语义分组 " +
        ", ".join(f"{PART_LABEL.get(g, g)}×{n}" for g, n in
                  sorted(groups.items(), key=lambda kv: -kv[1])))
    return parts, records


def main():
    a = parse_args()
    m = import_and_canonicalize(a["obj"])
    co, info = measure(m)
    arm = build_metarig(m, info["height"], info)
    if a.get("weights_from"):
        # 只生成骨架，不自动权重；权重从旧网格迁
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.pose.rigify_generate()
        rig = bpy.context.object
        rig.name = "Rig"
        bpy.ops.object.mode_set(mode="OBJECT")
        deform = sum(1 for b in rig.data.bones if b.use_deform)
        bpy.ops.object.select_all(action="DESELECT")
        m.select_set(True); rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type="ARMATURE_NAME")   # 仅加骨架修改器，不自动权重
        transfer_weights(m, a["weights_from"])
        arm_chain_weights(m, info, rig)
        leg_chain_weights(m, info, rig)
        glue_accessories_to_body(m, info)
        strip_side_bleed(m, info)
        bpy.context.view_layer.objects.active = m
        bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        counts = [sum(1 for g in v.groups if g.weight > 0.001) for v in m.data.vertices]
        wstats = {"unweighted": counts.count(0), "max_influences": max(counts),
                  "over4": sum(1 for c in counts if c > 4), "source": "transfer"}
        log(f"权重：{wstats}")
    else:
        rig, deform, wstats = generate_and_skin(m, arm, info)
    attach_texture(m, a.get("tex"))

    tag = a["tag"]
    out_blend = os.path.join(a["out_dir"], f"bind_{tag}.blend")
    out_glb = os.path.join(a["out_dir"], f"bind_{tag}.glb")
    out_json = os.path.join(a["out_dir"], f"bind_{tag}.json")

    bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
    log(f"保存 {out_blend}")

    if a["glb"]:
        bpy.ops.object.select_all(action="DESELECT")
        m.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", use_selection=True,
                                  export_skins=True, export_animations=False,
                                  export_def_bones=True, export_influence_nb=4,
                                  export_yup=True, export_apply=False)
        log(f"导出 {out_glb} ({os.path.getsize(out_glb)/1e6:.1f} MB)")

    if a.get("split"):
        parts, records = split_into_parts(m, rig, tag, a["out_dir"])
        split_blend = os.path.join(a["out_dir"], f"bind_{tag}_split.blend")
        bpy.ops.wm.save_as_mainfile(filepath=split_blend, compress=True)
        split_glb = os.path.join(a["out_dir"], f"bind_{tag}_split.glb")
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.gltf(filepath=split_glb, export_format="GLB", use_selection=True,
                                  export_skins=True, export_animations=False,
                                  export_def_bones=True, export_influence_nb=4,
                                  export_yup=True, export_apply=False)
        log(f"导出拆件版 {split_glb} ({os.path.getsize(split_glb)/1e6:.1f} MB, {len(parts)} 件)")
        info["split"] = {"parts": len(parts),
                         "glb_bytes": os.path.getsize(split_glb),
                         "names": [o.name for o in parts],
                         "manifest": records}

    info.update({"deform_bones": deform, "weights": wstats,
                 "glb_bytes": os.path.getsize(out_glb) if a["glb"] else None})
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    log(f"BIND_DONE {out_blend}")


main()
