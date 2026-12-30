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

## 动作对照

接上面的复跑命令。仅在内存中改变求解半径，测量始终用髋到膝的 39 mm 胶囊。

```powershell
python _rigcheck/spring/spring_inject.py "$o/v24.vrm.glb" "$o/control.glb" --skirt
$env:RIGCHECK_SPRING_NODE_MODULES = (Resolve-Path "rigcheck-binding/$d/绑定过程石山/vrm_engine_test/node_modules").Path
node "rigcheck-binding/$d/常服/v24-rebuild/motion.mjs" "$o/control.glb" "$o/candidate.spring.vrm.glb" 35 39 45 50 55 60
```

每组重载，60 Hz 预热 60 帧后测 120 帧。按足尖方向屈髋，步行只模拟双腿反相摆动 ±30° 和屈膝。单腿用一秒抬到 60°，坐姿双髋双膝用一秒屈到 90°，随后保持。选裙链累计权重超过 0.5 的 16,832 个顶点，逐帧 CPU 蒙皮。hits 为进入任一胶囊的顶点帧次，同帧同点只计一次。peak 为单帧最多点数，frame 为最深侵入帧，从 0 起，未侵入记 -1。

|动作|无碰撞 hits|39 mm hits|60 mm hits|最大深度 mm（无 / 39 / 60）|
|---|---:|---:|---:|---|
|静止|0|0|0|0 / 0 / 0|
|摆腿|352|352|352|6.72 / 6.72 / 6.72|
|左抬|43034|43034|32904|30.37 / 30.37 / 26.71|
|右抬|38263|38263|36977|26.53 / 26.53 / 25.42|
|坐姿|225905|258688|198113|38.77 / 38.91 / 37.49|

39 mm 坐姿累计侵入增加 14.5%。60 mm 虽有下降，坐姿第 57 帧仍接近骨轴。代理距离无法覆盖真实腿面、低权重裙片和裙摆外翻，不能据此升版或通过 S6。该帧的真实腿面核对见下节。

## 坐姿第 57 帧（85.5° 屈髋）

接上文，在仓外已有临时目录保存快照。设置 LIAN_FRAME_DIR 时只跑坐姿。Blender 用空场景运行，不加载工程。

```powershell
$r = "rigcheck-binding/$d/常服/v24-rebuild"
$env:LIAN_FRAME_DIR = "$o"
node "$r/motion.mjs" "$o/control.glb" "$o/candidate.spring.vrm.glb" 39 60
& $env:BLENDER -b --factory-startup --python-exit-code 1 -P "$r/surface.py"
Remove-Item Env:LIAN_FRAME_DIR
```

用运行时蒙皮坐标构建 BVH。三角形三个顶点均须满足对应条件，裙链总权重 > 0.5，单侧大腿权重 > 0.8（左 814 面、右 822 面）。按每侧相交裙面去重，三组第 0 帧均为零。第 57 帧无碰撞左/右 339/330 面，39 mm 为 303/254 面，60 mm 为 278/243 面。这里计单帧真实相交面，不能与整段代理顶点帧次互换。权重筛选会漏掉髋膝过渡区域，开放曲面最近距离没有正负号。

- three-vrm 的 VRMSpringBoneJoint._collision 只约束骨段末端。8 链各 3 节点形成 16 个求解关节，候选每个关节都读到两个碰撞体。60 mm 组逐面计算到 16 个末端的最短距离，左 272、右 236 个相交面完全在所有 20 mm 检测球外。左 155、右 124 个相交面三个顶点均无 ROOT 权重。求解后仍有最多 3.61 mm 的末端残余侵入。
- 60 mm 组最靠近骨轴的 GLB 顶点 47429（零基）由 SKIRT-0-2 和 SKIRT-1-2 分担 68.36% 和 31.64%。单骨变换后分别距对应末端 55.21、94.14 mm，距腿轴 27.66、61.73 mm。线性混合复算误差 < 0.001 mm，混合后距腿轴仅 1.51 mm。37.49 mm 是代理侵入，距筛选左腿面的无符号距离为 17.28 mm。
- 主因是前裙链间蒙皮超出末端碰撞覆盖，混合进一步拉向腿轴。左侧重点查 0/1，右侧查 0/7。优先在实验副本比较补链与局部限权，复查相交面、外翻和全段动作。未更改基准版或历史工程。

### 前裙局部权重对照

在原 motion.mjs 命令前设置 LIAN_TRIAL_DIR 为独立临时目录，取消 LIAN_FRAME_DIR，
半径只传 60。仍传 control.glb 和 candidate.spring.vrm.glb，实验模式只加载后者。
保持环境变量，用 blender -b --factory-startup --python-exit-code 1 -P compare.py。
目录约需 0.5 GB，二进制帧只留本地。

在 16832 个裙点中选出恰含 0/1 或 0/7 两条编号链的 3560 点。
链总权重取 p 次方后按原两链合计归一，链内比例、裙根和其他权重不变。
每动作 120 帧，固定 21661 张裙面与左右 814/822 张高权重大腿面。
下表按侧去重后累加相交裙面数，同面同时交两腿计两次。它衡量交线覆盖，不代表穿入体积。

| p | 静止 | 步行 | 左抬 | 右抬 | 坐姿 | 坐姿峰值 | 坐姿第 57 帧 L/R |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 原权重 | 0 | 48 | 22514 | 19221 | 48754 | 647 | 278/243 |
| 2 集中 | 0 | 48 | 21994 | 19453 | 47157 | 645 | 244/236 |
| 0.5 均摊 | 0 | 48 | 22218 | 19148 | 51141 | 669 | 285/258 |

集中后坐姿代理命中从 198113 降至 173393，真实相交仅降 3.28%，右抬增加 1.21%。
坐姿最大顶点偏移 20.41 mm，均摊为 22.32 mm。两者均不采纳。
下一步独立验证前裙补链，保留原权重组对照。实验不写回工程或交付物。

### 前裙中间链对照

沿用上节命令，另设 LIAN_MID=1 和新的 LIAN_TRIAL_DIR。等 Node 退出再运行 Blender。
仅在内存中复制 0 号链，绕裙根局部 Y 轴转 ±22.5°，8 号位于 0/1 之间，
9 号位于 0/7 之间。两链沿用 0 号链弹簧参数与两组大腿碰撞体，新增四个有效关节。
bare 只加链，bound 还把同层相邻链权重 a、b 中的 2×min(a,b) 交给中间链，
较强原链保留差值，缺同层配对则不变。3560 个候选中 3555 个有配对。
保留四槽、裙根权重与拓扑，检查绑定姿势位移小于 0.01 mm。

| 组别 | 静止 | 步行 | 左抬 | 右抬 | 坐姿 | 坐姿峰值 | 坐姿第 57 帧 L/R |
|---|---:|---:|---:|---:|---:|---:|---:|
| 原八链 | 0 | 48 | 22514 | 19221 | 48754 | 647 | 278/243 |
| bare | 0 | 48 | 22514 | 19221 | 48754 | 647 | 278/243 |
| bound | 0 | 48 | 23160 | 20612 | 56331 | 664 | 310/279 |

bare 在五动作全部 600 帧的采样点坐标与原组逐值相同。
bound 坐姿代理命中从 198113 降到 103758，但真实腿面相交计数增加 15.54%。
相对原组最大裙点偏移依次为 3.53、3.53、42.48、42.28、78.86 mm。
本次结果只适用于 60 mm 碰撞体和上述重分配方案。相交面数无法衡量穿入深度或体积。
两组均不采用，未生成新交付件。
