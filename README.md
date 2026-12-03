# rigcheck-binding

3D 角色资产链的**成品层**（绑定成品 / 交付件）。与另外五仓并列：

| 仓 | 装什么 |
|---|---|
| `AI-3d-model-library` | 文档、`AGENTS.md`、每资产 `asset.json` + `说明.md` |
| `rigcheck-tools` | 探针 / 闸门 / `run.py` 代码 |
| `rigcheck-data` | 读数与台账（`status.json`、`critique/`、`uv/`） |
| `rigcheck-assets` | 不变量层：参考图 + 生成源 |
| `rigcheck-dist` | 冻结层清单 + `fetch.py`，字节在 Release |
| **本仓** | **绑定成品：可交付的 `.blend` / `.glb`** |

本仓根 = **绑定根**（binding root）。目录结构与资产根对齐，`asset.json` 里的交付指针可以在本仓内直接解析。

## 当前内容（2026-12-03）

**空仓**。原 `碧蓝航线-独角兽 / 幸福乐章` 的交付副本已于 2026-12-03 从本仓移除。

- 移除原因：该件是路线C 的 4K PNG 烘焙版（**51,239 面 / 73 骨**，GLB 42.28 MiB），
  本身不是高精度绑定，但 40 MiB 的烘焙贴图体积不适合云端；后续按智能网格 + 素材重绑后再重新发布。
- 本仓当前**没有可用交付件**。

## 云端快速取用

```bash
git clone https://github.com/eghrhegpe/rigcheck-binding
# 当前为空仓；重绑后的成品再追加进来
```

## 边界

- 本仓只收**成品**。参考图 / 生成源在 `rigcheck-assets`；要完整工作树（含 refs、生成源）以 `assets-3d-model` 或 `rigcheck-assets` 为准。
- `asset.json` 里的 `refs.*` 指向 `参考图/`、`生成源*/`，这些路径在本仓**不存在**，属预期：本仓是绑定根，不是不变量层。
- 单文件必须 < 100 MB（GitHub 硬限）。
- `.work/`、中间件、`*.blend1` 不进本仓（`.gitignore` 已挡）。
- 成品是派生件：绑定方案一变就重出。不要在本仓手改 `asset.json` 指针；改完回 `assets-3d-model` 用 `run.py deliver` 重出并更新本仓副本。
