"""裙/发/袖链密度参数扫描 — 马庭芦花（试点: 裙链 3x3 网格）.
用法: python sweep_driver.py
每组合: stageA_sweep(az,zl,hseg,sseg) → stageB → glb_probe --poses, 读数入 CSV.
产出: sweep_results.csv, 各组合 .work/sweep/c_<az>_<zl>_<hseg>_<sseg>/
"""
import json, os, shutil, subprocess, sys, csv

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
WORK = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(WORK))  # assets-3d-model
OBJ = os.path.join(os.path.dirname(WORK), "obj原始模型", "马庭芦花-v4.obj")
SWEEP = os.path.join(WORK, "sweep")
PROBE = os.path.join(ROOT, "_rigcheck", "glb_probe.py")
STAGEA = os.path.join(WORK, "rig_luhua_stageA_sweep.py")
STAGEB = os.path.join(WORK, "rig_luhua_stageB.py")

# 试点: 裙链方位 x 层数 (发/袖用默认) — 9 组合
# 命令行可覆盖: python sweep_driver.py "az,zl,hseg,sseg;..."（不传则跑默认 3x3）
COMBOS = [(az, zl, 5, 3) for az in (8, 12, 16) for zl in (3, 5, 7)]
if len(sys.argv) > 1:
    COMBOS = [tuple(int(x) for x in c.split(",")) for c in sys.argv[1].split(";") if c.strip()]


def run(cmd, tag, marker="DONE"):
    r = subprocess.run(cmd, capture_output=True, text=True)
    ok = marker in (r.stdout + r.stderr)
    if not ok:
        tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
        print(f"  !! {tag} 失败:", *tail, sep="\n     ", flush=True)
    return ok, r.stdout + r.stderr


def main():
    os.makedirs(SWEEP, exist_ok=True)
    rows = []
    csv_path = os.path.join(SWEEP, "sweep_results.csv")
    for az, zl, hseg, sseg in COMBOS:
        tag = f"c{az}_{zl}_{hseg}_{sseg}"
        outdir = os.path.join(SWEEP, tag)
        os.makedirs(outdir, exist_ok=True)
        print(f"== {tag} ==", flush=True)
        ok, _ = run([BLENDER, "-b", "--factory-startup", "-P", STAGEA, "--",
                     OBJ, outdir, str(az), str(zl), str(hseg), str(sseg)], "stageA")
        if not ok:
            rows.append([tag, az, zl, hseg, sseg] + ["STAGEA_FAIL"] + [""] * 6)
            continue
        ok, _ = run([BLENDER, "-b", "--factory-startup", "-P", STAGEB, "--",
                     os.path.join(outdir, "stageA.blend"), outdir], "stageB")
        if not ok:
            rows.append([tag, az, zl, hseg, sseg] + ["STAGEB_FAIL"] + [""] * 6)
            continue
        glb = os.path.join(outdir, "luhua_rigged_v1.glb")
        ok, _ = run([BLENDER, "-b", "--factory-startup", "-P", PROBE, "--",
                     "--glb", glb, "--out", os.path.join(outdir, "probe.json"),
                     "--poses"], "probe", marker="report →")
        rep = json.load(open(os.path.join(outdir, "rigging_report_v1.json"), encoding="utf-8"))
        row = [tag, az, zl, hseg, sseg]
        if ok and os.path.exists(os.path.join(outdir, "probe.json")):
            pr = json.load(open(os.path.join(outdir, "probe.json"), encoding="utf-8"))
            worst = pr.get("worst") or [{}]
            row += [pr.get("bones_deform"), pr.get("poses_run"), pr.get("failed_poses"),
                    round(max(w.get("max_mm", 0) for w in worst), 1),
                    sum(w.get("gt_edge", 0) for w in worst),
                    round(pr.get("gate_mm", 0), 1)]
        else:
            row += ["PROBE_FAIL"] + [""] * 5
        rows.append(row)
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["combo", "az", "zl", "hseg", "sseg", "joints", "poses",
                        "failed", "worst_mm", "gt_edge_sum(top15)", "gate_mm"])
            w.writerows(rows)
        print(f"  -> {row}", flush=True)
        # 中间件瘦身: probe/blend 保留, stageA 大文件删
        for junk in ("stageA.blend", "luhua_rigged_v1.blend", "luhua_rigged_v1.blend1"):
            p = os.path.join(outdir, junk)
            if os.path.exists(p):
                os.remove(p)
    print("SWEEP_DONE", flush=True)


if __name__ == "__main__":
    main()
