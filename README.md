# Stage Lab（kpop翻跳）

面向 K-pop 翻跳学习者的 iPhone 练习 App。当前重点：在 macOS 本机把多人练习视频变成单人 9:16 直拍（fancam）。

想知道进度看 [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md)，想知道下一步看 [docs/ROADMAP.md](docs/ROADMAP.md)，全部文档的索引在 [docs/README.md](docs/README.md)。

## 目录

| 目录 | 内容 |
|---|---|
| `kpop/` | iOS App（SwiftUI + SwiftData）。`App` 启动与环境、`Domain` 业务规则、`Core` 网络／存储／服务、`Models` 数据模型、`Router` 导航、`Views` 按功能分页面 |
| `kpopTests/`、`kpopUITests/` | iOS 单元测试（子目录与 `kpop/` 的分层对应）和界面测试 |
| `backend/api/`、`backend/tests/` | FastAPI 后端和测试 |
| `backend/workers/analysis/` | 本地 AI Worker（检测、跟踪、姿态）和离线直拍包 `fancam_demo`，测试在其 `tests/` |
| `infra/terraform/` | GCP 基础设施 |
| `scripts/fancam/` | **当前直拍流程 v3.x**：导出成员样本 → 提取姿态 → 渲染 |
| `scripts/trophy/` | 《Trophy》v1/v2 人工锚点渲染，冻结参考 |
| `scripts/*.py` | r10–r16 多模型实验，冻结 |
| `scripts/*.sh` | 环境准备、演示和检查入口 |
| `tests/fancam/` | 直拍 v3.x 的测试与检查工具；`reviews/` 是各版本独立验收的脚本和结果 |
| `tests/multimodel_*/` | r10–r16 实验的回归检查与证据，冻结 |
| `docs/` | 文档 |

## 检查命令

| 范围 | 命令 | 环境 |
|---|---|---|
| 后端 | `./scripts/verify-backend.sh` | 任意 |
| 直拍与 Worker | `./scripts/verify-fancam.sh` | 任意；缺本机数据的测试会跳过并说明原因 |
| iOS | `./scripts/verify-ios.sh` | Mac + Xcode |
| 本地 AI 环境 | `./scripts/verify-local-ai.sh` | Mac，需先运行 `./scripts/bootstrap-local-ai.sh` |

## 不能移动或修改的文件

下列文件的内容哈希和路径被 r16 回归记录锁定（见 `tests/multimodel_acceptance/check_render_prefix.py`、`check_r16.py`），移动或改动都会让历史结果无法复核：

- `scripts/render-combined-trial.py`、`scripts/audit-track-identities.py`、`scripts/compare-gap-models.py`
- `tests/multimodel_render/` 中的 `compare_short.py`、`test_inferred_times.py`、`run_full_regression.py`、`preparation-final.json`
- `tests/multimodel_tracking/` 中的 `check_full_regression.py`、`four-way-gap-preflight.json`

源视频、模型权重、锚点、真值标注和成片都不入库。本机数据位置见 `tests/local_paths.py`。
