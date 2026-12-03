"""修 luhua joints.json：右臂整链被侧偏特征挡深度崩到底。
病情比丛雨复杂：左肘也崩(0.7589≈肩同高,正常肘应明显低于肩)，不能直接镜像肘。
- 腕/手尖：镜像左侧(左腕0.4968/手尖0.4158可信,单调降)
- 肘：左侧本身错,用 mesh 几何量测左肘高度0.6493(z分量)修正,右侧同高
  (左肘几何量测=外缘质心(0.1187,0.6493,-0.0334),只取z=0.6493; y不同源不混用)
- 肩/腿：已对称保留
"""
import json, shutil

P = r"D:\GameDev\assets-3d-model\千恋万花-马庭芦花\.work\tripo_redo\joints.json"
d = json.load(open(P, encoding="utf-8"))
j = d["joints"]
shutil.copy(P, P + ".pre_armfix.bak")
print("已备份 -> joints.json.pre_armfix.bak")

# 腕/手尖: 右=镜像左 (x取反,y/z用左值)
for L, R in [("left_wrist", "right_wrist"), ("left_hand_tip", "right_hand_tip")]:
    old = j[R][:]
    lft = j[L]
    j[R] = [-lft[0], lft[1], lft[2]]
    print("%s: %s -> %s (镜像自 %s)" % (R, [round(v,4) for v in old], [round(v,4) for v in j[R]], L))

# 肘: 左侧本身崩, 用几何量测 z=0.6493 修正左右肘 z; x保留原值(左右各自的外侧x可信)
ELBOW_Z = 0.6493
for side, name in [(-1, "right_elbow"), (1, "left_elbow")]:
    old = j[name][:]
    j[name][2] = ELBOW_Z
    print("%s: %s -> z=%.4f (几何量测)" % (name, [round(v,4) for v in old], ELBOW_Z))

json.dump(d, open(P, "w", encoding="utf-8"), indent=2)

print("\n=== 修后校验 ===")
for k in ["shoulder","elbow","wrist","hand_tip","thigh","knee","ankle"]:
    l, r = j["left_"+k], j["right_"+k]
    print("  %-10s x镜像和=%+.4f z差=%+.4f" % (k, l[0]+r[0], r[2]-l[2]))
print("\n左臂链 z: 肩%.4f->肘%.4f->腕%.4f->手尖%.4f"%(j['left_shoulder'][2],j['left_elbow'][2],j['left_wrist'][2],j['left_hand_tip'][2]))
print("右臂链 z: 肩%.4f->肘%.4f->腕%.4f->手尖%.4f"%(j['right_shoulder'][2],j['right_elbow'][2],j['right_wrist'][2],j['right_hand_tip'][2]))
