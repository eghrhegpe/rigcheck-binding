一句话：莲·常服 v24 两个大腿胶囊的重建候选，仅用于实验。
服役：配合 spring_inject.py --skirt --colliders 使用。
来源：工程 SHA256 c4aabfdac5d6d3d87f4b78e9d48d31bbe2a880ebcb71c571df2a47d0ae82df0c，Blender 5.2.3。
状态：未找回原始形状，未替换基准版，保留所有历史工程。

## 调用边界

生成侧见 rigcheck-assets 的莲/说明.md（常服 G4、Tripo P2）。带动作 GLB 用于重定向，未确认能从它重建 v24 绑定。绑定侧以 rigcheck-dist 下该角色 asset.json 的 files.blend 为起点，保留资源仓供导出时解析贴图。
下列前两条 Python 命令重导 GLB 并生成 files.vrm 对应的基础 VRM。后两条单独注入并回读弹簧候选。此次重导基础 VRM 摘要 301f67d5… 与台账 900a1714… 不同，禁止据此覆盖历史件。

## 复跑

在主仓根执行，将 BLENDER 指向 Blender，输出放在仓外临时目录。
若资源仓位于非标准目录，设置 RIGCHECK_ASSETS。无需保存工程。

```powershell
$d = '永不枯萎的世界与终焉之花-莲'
$b = (Get-Item "rigcheck-dist/$d/常服/绑定工作区*/莲*24.blend").FullName
$o = New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid()))
python _rigcheck/run.py glb_export $b --out "$o/v24.glb"
python _rigcheck/vrm/vrm_patch.py "$o/v24.glb" "$o/v24.vrm.glb" --version v24
python _rigcheck/spring/spring_inject.py "$o/v24.vrm.glb" "$o/candidate.spring.vrm.glb" --skirt --colliders "rigcheck-binding/$d/常服/v24-rebuild/thigh-candidate.json"
python _rigcheck/spring/spring_probe.py "$o/candidate.spring.vrm.glb" --run --all-tips --node-modules "rigcheck-binding/$d/绑定过程石山/vrm_engine_test/node_modules" --out "$o/readback.json"
```

## 依据与边界

- 端点取重导 GLB 的 DEF-thigh 和 DEF-shin 同侧节点世界坐标，单位米。静止网格中取大腿权重超过 0.8、沿骨轴投影在骨长 20% 至 80% 的顶点。左 483 点、右 470 点到轴线距离的中位数分别是 38.95 和 38.75 mm，统一取整到 39 mm。
- 旧回读仅记录组和节点。候选与 v24 的 parse.spring 旧字段完全相同，新增 colliders 保存局部几何。候选 10,338,384 字节，比历史记录少 40 字节，不能据此认定原版形状或交付等价。
- 若找回历史 spring.vrm.glb，先核对历史摘要 80fb0c38…，再用 spring_probe 回读局部 offset、tail、radius 和形状，逐项比对后再决定是否采用。

## 已结束的实验

在 rigcheck-binding 提交 50114d2 的同目录可查完整脚本、命令和读数。需要复核时在仓外用 git worktree add --detach <新目录> 50114d2 恢复，实验脚本不参与上述重导。

- 60 mm 组坐姿第 57 帧左右腿相交裙面 278/243，其中 272/236 面完全在关节检测球外。链间混合蒙皮仍会把裙面拉向腿轴。
- 集中权重使坐姿相交计数下降 3.28%，右抬增加 1.21%。单独补链五动作 600 帧采样坐标不变。补链并转权后坐姿代理命中下降 47.63%，真实腿面相交计数却从 48754 升至 56331。均未采用。相交计数不代表穿入体积，未验收 S6。
