一句话：莲·常服 v24 两个大腿胶囊的重建候选，仅用于实验。
服役：配合 spring_inject.py --skirt --colliders 使用。
来源：工程 SHA256 c4aabfdac5d6d3d87f4b78e9d48d31bbe2a880ebcb71c571df2a47d0ae82df0c，Blender 5.2.3。
状态：未找回原始形状，未替换基准版，保留所有历史工程。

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
- 对照组去掉 --colliders 及其参数。默认探针以阶跃四元数覆盖原旋转，不能直接模拟从静止姿态抬腿。实验用 measure.mjs 临时副本，将两处 bone.quaternion.copy(q) 改为 bone.quaternion.multiply(q)，旋转轴改为局部 X，分别设置 --drive-bone leftUpperLeg / rightUpperLeg 和 --step-deg 60 / -60。左 +60° 和右 -60° 时，候选裙链 2 和 6 的末端最大位移分别为 55.45 和 65.96 mm，与无碰撞对照有差异。仅证明有响应，未验证整段动作穿模、坐姿或 S6。
- 若找回历史 spring.vrm.glb，先核对历史摘要 80fb0c38…，再用 spring_probe 回读局部 offset、tail、radius 和形状，逐项比对后再决定是否采用。
