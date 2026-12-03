# rigcheck-binding

3D 角色资产链的**成品层**（绑定成品 / 交付件）。与另外五仓并列：

| 仓 | 装什么 |
|---|---|
| `AI-3d-model-library` | 文档、`AGENTS.md`、每资产 `asset.json` + `说明.md` |
| `rigcheck-tools` | 探针 / 闸门 / `run.py` 代码 |
| `rigcheck-data` | 读数与台账（`status.json`、`critique/`、`uv/`） |
| `rigcheck-assets` | 不变量层：参考图 + 生成源 |
| `rigcheck-dist` | 冻结层清单 + `fetch.py`，字节在 Release |
| **本仓** | **绑定成品：可交付的 `.blend` / `.glb`（只收小体积、已验证件）** |

本仓根 = **绑定根**（binding root）。目录结构与资产根对齐，`asset.json` 里的交付指针可以在本仓内直接解析。

## 目录规约（2026-12-03 定）

```
<资产>/<服装>/绑定工作区（<生成线>）/xxxx.blend
<资产>/<服装>/绑定工作区（<生成线>）/xxxx.glb
```

- **一条生成线一个工作区**：`tripo-p2.0`、`hunyuan3d-3.0`、`hunyuan3d-3.1`、`hunyuan3d-v3.0`。
  同服装多线时必须分目录，不许混在一个平铺目录里（`docs/738` 方案 F）。
- **高精度源不建工作区**：`生成源（tripo3d-h3.1）/高精度/` 这类只作烘焙/参考的件，不设绑定工作区，
  也不许作为 `绑定工作区` 的输入；绑定只从**智能网格 / 图生低模**进。
- 旧平铺 `绑定成品/` 按「老件不迁」保留，指针逐位不动；只在资产要出第二套服装时按需迁移。

## 当前内容（2026-12-03）

**空仓**。原 `碧蓝航线-独角兽 / 幸福乐章` 的交付副本已移除（路线C 的 4K PNG 烘焙版，51,239 面 / 73 骨，
GLB 42.28 MiB，不是高精度绑定但体积不适合云端）；待按智能网格 + 素材重绑后再重新发布。

## 发布边界（决定）

1. **不全量塞 git**：全量成品层 64 个 `.blend/.glb`、约 1067 MB，其中 `unicorn_girl_rigged_v7.blend`
   103.1 MB，超过 GitHub 单文件 100 MB 硬限。全量走 **`rigcheck-dist` 的 Release 附件 + `fetch.py` 清单**，
   或 LFS；不进本仓 git 历史。
2. **本仓只收小体积、已验证件**：单文件 < 100 MB，且过了 `glb_gate` / `glb_probe` / `status`。
   没有读数、体积可疑（>30 MB 且非高精度可解释）的件不发。
3. **按资产逐件发布**，不做 12 资产一次性全量冻结；每件重绑 → 探针 → `manifest` → 再发布。

## 云端快速取用

```bash
git clone https://github.com/eghrhegpe/rigcheck-binding
# 当前为空仓；重绑后的成品再追加进来
```

## 边界

- 本仓只收**成品**。参考图 / 生成源在 `rigcheck-assets`；要完整工作树（含 refs、生成源）以 `assets-3d-model` 或 `rigcheck-assets` 为准。
- `asset.json` 里的 `refs.*` 指向 `参考图/`、`生成源*/`，这些路径在本仓**不存在**，属预期：本仓是绑定根，不是不变量层。
- `.work/`、中间件、`*.blend1` 不进本仓（`.gitignore` 已挡）。
- 成品是派生件：绑定方案一变就重出。不要在本仓手改 `asset.json` 指针；改完回 `assets-3d-model` 用 `run.py deliver` 重出并更新本仓副本。
