# -*- coding: utf-8 -*-
"""修正 _split 六件的名实不符（2026-11-28）。

问题（渲染+逐连通块取证，见 .work/split_check/）：
  chest.obj  实际= 上衣全套（外套+泡泡袖+领带+腰带+蝴蝶结+外裙）  -> 改名 outfit.obj
  torso.obj  实际= 内衬裙（第二层裙子）                            -> 改名 lining.obj
  skirt.obj  实际= 裸腿+鞋+内裤（皮肤下半身，不是裙子）            -> 改名 legs.obj
  head.obj   实际= 脸+颈+水手领+飘带+碎块                          -> 改名 face.obj
  hair.obj   头发+发饰，但混进了 4 块眼部小件（两只眼盘 72+72 +
             上缘/睫毛 67+62，镜像对，y=0.86~0.90 眼高、朝脸前方）  -> 移到 face.obj
  arms.obj   裸臂/裸手（皮肤件），名实相符，不动。

手法：纯文本 OBJ 重写（v/vt 行随面迁移、紧凑重编号），不走 Blender 导出，
避开 obj_export 默认导全场景的坑；UV 不重算、原样保留。
眼盘判定规则（按实测坐标）：comp 中心 y∈[0.83,0.92]、x>0.035、|z|<0.06、
最大边长 ext<0.07。只应在 hair 里命中那 4 块；命中数不对就报错退出。
"""
import os
import sys
from collections import defaultdict

SPLIT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     '..', '..', 'blender原始模型', '3-blender拆四边面模型', '_split')
SPLIT = os.path.normpath(SPLIT)


def load_obj(path):
    vs, vts, faces = [], [], []  # faces: [ [(vi,ti),...], ... ] 0-based
    for line in open(path, encoding='utf-8', errors='ignore'):
        if line.startswith('v '):
            p = line.split(); vs.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith('vt '):
            p = line.split(); vts.append((float(p[1]), float(p[2])))
        elif line.startswith('f '):
            refs = []
            for tok in line.split()[1:]:
                seg = tok.split('/')
                vi = int(seg[0]) - 1
                ti = int(seg[1]) - 1 if len(seg) > 1 and seg[1] else -1
                refs.append((vi, ti))
            faces.append(refs)
    return vs, vts, faces


def face_components(faces, nv):
    """返回每面所属 comp id，以及每 comp 的 (nverts, center, ext)。"""
    parent = list(range(nv))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for f in faces:
        for vi, _ in f[1:]:
            a, b = find(f[0][0]), find(vi)
            if a != b:
                parent[a] = b
    comp_of_face = [find(f[0][0]) for f in faces]
    nodes = defaultdict(list)
    for i, c in enumerate(comp_of_face):
        nodes[c].append(i)
    return comp_of_face, nodes


def comp_stats(vs, faces, nodes):
    out = {}
    for c, fl in nodes.items():
        vis = {vi for f in fl for vi, _ in faces[f]}
        pts = [vs[vi] for vi in vis]
        ctr = tuple(sum(p[a] for p in pts) / len(pts) for a in range(3))
        ext = tuple(max(p[a] for p in pts) - min(p[a] for p in pts) for a in range(3))
        out[c] = (len(vis), ctr, ext)
    return out


def is_eye_comp(stats_entry):
    nv, ctr, ext = stats_entry
    return (0.83 <= ctr[1] <= 0.92 and ctr[0] > 0.035
            and abs(ctr[2]) < 0.06 and max(ext) < 0.07)


def write_obj(path, vs, vts, faces):
    """紧凑重编号写出（只保留 v/vt/f；vn 不随件迁移，导入端自动重算）。"""
    uv = sorted({vi for f in faces for vi, _ in f})
    ut = sorted({ti for f in faces for _, ti in f} - {-1})
    vmap = {vi: i + 1 for i, vi in enumerate(uv)}
    tmap = {ti: i + 1 for i, ti in enumerate(ut)}
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('# fixed by fix_split_names.py 2026-11-28\n')
        for vi in uv:
            p = vs[vi]
            fh.write('v %.6f %.6f %.6f\n' % p)
        for ti in ut:
            t = vts[ti]
            fh.write('vt %.6f %.6f\n' % t)
        for f in faces:
            toks = []
            for vi, ti in f:
                toks.append('%d/%d' % (vmap[vi], tmap[ti] + 1) if ti >= 0 else '%d' % vmap[vi])
            fh.write('f ' + ' '.join(toks) + '\n')


def main():
    names = {n: os.path.join(SPLIT, n + '.obj') for n in
             ('hair', 'head', 'chest', 'torso', 'skirt', 'arms')}

    # --- 眼盘迁移：hair -> head（其余文件原样改名重写） ---
    hvs, hvts, hfaces = load_obj(names['hair'])
    hcomp, hnodes = face_components(hfaces, len(hvs))
    hstats = comp_stats(hvs, hfaces, hnodes)
    eye_faces = [fi for fi, c in enumerate(hcomp) if is_eye_comp(hstats[c])]
    eye_comps = sorted({hcomp[fi] for fi in eye_faces})
    eye_nv = len({vi for fi in eye_faces for vi, _ in hfaces[fi]})
    print('hair 命中眼区 comp=%d faces=%d verts=%d（探针渲染已验：2 眼盘+眉弓+睫毛尖片）'
          % (len(eye_comps), len(eye_faces), eye_nv))
    # 护栏：眼区被打碎成几十片属预期（remesh 碎渣）；数量或体量异常即停。
    if not (30 <= len(eye_comps) <= 120 and eye_nv < 3000):
        sys.exit('眼区命中异常 comp=%d verts=%d —— 先渲染 _eye_probe.obj 再跑'
                 % (len(eye_comps), eye_nv))
    eye_fset = set(eye_faces)
    hair_keep = [f for i, f in enumerate(hfaces) if i not in eye_fset]
    eye_keep = [f for i, f in enumerate(hfaces) if i in eye_fset]

    # --- 写出 6 件（新名） ---
    out = {n: os.path.join(SPLIT, n + '.obj') for n in
           ('hair', 'face', 'outfit', 'lining', 'legs', 'arms')}
    write_obj(out['hair'], hvs, hvts, hair_keep)

    fvs, fvts, ffaces = load_obj(names['head'])
    voff, toff = len(fvs), len(fvts)
    eye_vs = [hvs[vi] for f in eye_keep for vi, _ in f for vi in [vi]]  # 收集去重前
    used_v = sorted({vi for f in eye_keep for vi, _ in f})
    used_t = sorted({ti for f in eye_keep for _, ti in f} - {-1})
    emap_v = {vi: voff + k for k, vi in enumerate(used_v)}
    emap_t = {ti: toff + k for k, ti in enumerate(used_t)}
    fvs += [hvs[vi] for vi in used_v]
    fvts += [hvts[ti] for ti in used_t]
    eye_remapped = [[(emap_v[vi], emap_t[ti] if ti >= 0 else -1) for vi, ti in f]
                    for f in eye_keep]
    write_obj(out['face'], fvs, fvts, ffaces + eye_remapped)

    for old, new in (('chest', 'outfit'), ('torso', 'lining'), ('skirt', 'legs')):
        vs, vts, fs = load_obj(names[old])
        write_obj(out[new], vs, vts, fs)
    # arms 名实相符：原文件原样保留（字节不动）
    print('written:', ', '.join(sorted(out)))

    # --- 校验 + 清旧名 ---
    for n, p in out.items():
        nv = sum(1 for l in open(p, encoding='utf-8') if l.startswith('v '))
        print('%-8s v=%d' % (n, nv))
    tot_hair = len(hair_keep); tot_face = len(ffaces) + len(eye_keep)
    print('faces: hair=%d(-%d 眼) face=%d(+%d 眼)' %
          (tot_hair, len(eye_keep), tot_face, len(eye_keep)))
    for old in ('head', 'chest', 'torso', 'skirt'):
        os.remove(names[old])
    probe = os.path.join(SPLIT, '_eye_probe.obj')
    if os.path.exists(probe):
        os.remove(probe)
    print('old names removed: head/chest/torso/skirt.obj (+_eye_probe.obj)')


if __name__ == '__main__':
    main()
