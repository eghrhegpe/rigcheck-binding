"""修 congyu joints.json：右臂关节被侧偏特征挡深度 → 用对称的左臂镜像取回。
mesh 身体带(band3-6)已证左右对称(发饰偏在 band9 头顶，不影响手臂)，故 right = mirror(left)。
左臂全链可信(肩0.740→肘0.610→腕0.528→手尖0.510 单调降)，右臂 hand_tip z=0.0199 贴地=崩。
"""
import json, shutil

P = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\tripo_redo\joints.json"
d = json.load(open(P, encoding="utf-8"))
j = d["joints"]
shutil.copy(P, P + ".pre_armfix.bak")
print("已备份 -> joints.json.pre_armfix.bak")

pairs = [("left_shoulder", "right_shoulder"),
         ("left_elbow", "right_elbow"),
         ("left_wrist", "right_wrist"),
         ("left_hand_tip", "right_hand_tip"),
         ("left_thigh", "right_thigh"),
         ("left_knee", "right_knee"),
         ("left_ankle", "right_ankle")]

for L, R in pairs:
    old = j[R][:]
    lft = j[L]
    j[R] = [-lft[0], lft[1], lft[2]]   # x 取反，y/z 用左侧值
    print("%s: %s -> %s  (镜像自 %s)" % (R, [round(v,4) for v in old], [round(v,4) for v in j[R]], L))

json.dump(d, open(P, "w", encoding="utf-8"), indent=2)

print("\n=== 修后对称校验(x镜像和~0, z差~0) ===")
for L, R in pairs:
    l, r = j[L], j[R]
    print("  %-14s x镜像和=%+.4f z差=%+.4f" % (L[5:], l[0]+r[0], r[2]-l[2]))
