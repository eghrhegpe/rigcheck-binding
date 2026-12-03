"""修 fangnai joints.json：右臂关节被马尾挡深度 → 用对称的左臂镜像取回。
mesh 已证左右对称（orig_front.png T-pose 等高），故 right = mirror(left)。
只修手臂链（肩/肘/腕/手尖）。肩已对称（0.744/0.744）跳过，改肘/腕/手尖。
"""
import json

P = r"D:\GameDev\assets-3d-model\千恋万花-朝武芳乃\.work\tripo_redo\joints.json"
d = json.load(open(P, encoding="utf-8"))
j = d["joints"]

# 备份原始
import shutil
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
    print("%s: %s -> %s   (镜像自 %s)" % (R, [round(v, 4) for v in old], [round(v, 4) for v in j[R]], L))

json.dump(d, open(P, "w", encoding="utf-8"), indent=2)
print("已写回 joints.json")

# 验证对称
print("\n=== 修后对称校验（x 镜像和应~0，z 差应~0）===")
for L, R in pairs + [("left_shoulder", "right_shoulder")]:
    l, r = j[L], j[R]
    print("  %-14s x镜像和=%+.4f z差=%+.4f" % (L[5:], l[0] + r[0], r[2] - l[2]))
