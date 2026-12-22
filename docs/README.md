# 文档索引

## 当前有效

| 文档 | 回答什么问题 |
|---|---|
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | 现在做到哪了，每轮的验证证据 |
| [ROADMAP.md](ROADMAP.md) | 接下来按什么顺序做，怎样算完成 |
| [DEVELOPMENT_BLUEPRINT.md](DEVELOPMENT_BLUEPRINT.md) | 最高开发蓝本：目标、规则、验收门禁。与其他文档冲突时以它为准 |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | 已确认的问题 |
| [PRODUCT_DESIGN.md](PRODUCT_DESIGN.md) | 产品背景与设计 |
| [coordination/](coordination/) | 各工作组的职责和交接：[REGISTRY](coordination/REGISTRY.md)、[tracking](coordination/tracking.md)、[render](coordination/render.md)、[review](coordination/review.md) |
| `fancam-demo-ground-truth.template.json` | 真值标注模板。程序从 `docs/` 读取同名的 `.local.json`，所以留在这里 |

## 操作指南（guides/）

| 文档 | 内容 |
|---|---|
| [ios-baseline.md](guides/ios-baseline.md) | iOS 环境、测试与检查命令 |
| [local-domain-foundation.md](guides/local-domain-foundation.md) | iOS 本地分层讲解 |
| [local-ai-demo.md](guides/local-ai-demo.md) | 在 Mac 上跑后端 + AI 演示 |
| [DESKTOP_FANCAM.md](guides/DESKTOP_FANCAM.md) | 离线直拍包命令行用法 |
| [MODEL_LICENSES.md](guides/MODEL_LICENSES.md) | 模型与许可证 |
| [ACCEPTANCE_TEMPLATE.md](guides/ACCEPTANCE_TEMPLATE.md) | AI 演示验收记录模板 |
| [fancam-demo-component-scorecard.md](guides/fancam-demo-component-scorecard.md) | 组件选择评分表 |

后端说明在 [backend/README.md](../backend/README.md)，《Trophy》v1/v2 说明在 [scripts/trophy/README.md](../scripts/trophy/README.md)。

## 归档（archive/）

只供查历史，接手不必读。包含旧状态与旧路线图、工作组旧记录、最初的产品需求（`DanceApp_PRD.md`）、2026-07-21 验收记录，以及已执行完的各阶段计划（`plans/`）和规格（`specs/`）。

归档正文保留当时的写法，其中的旧路径按下表对应（2026-12-22 整理）：

| 旧路径 | 现路径 |
|---|---|
| `DEVELOPMENT_BLUEPRINT.md` | `docs/DEVELOPMENT_BLUEPRINT.md` |
| `DanceApp_PRD.md` | `docs/archive/DanceApp_PRD.md` |
| `docs/superpowers/plans/`、`docs/superpowers/specs/` | `docs/archive/plans/`、`docs/archive/specs/` |
| `docs/development/`、`docs/ai/`、`docs/DESKTOP_FANCAM.md`、`docs/fancam-demo-component-scorecard.md` | `docs/guides/`（`ACCEPTANCE_2026-07-21.md` 在 `docs/archive/`） |
| `scripts/trophy/render_v3.py`、`extract_target_pose.py` | `scripts/fancam/` |
| `tests/trophy/`、`tests/multimodel_render/test_render_v3_reacquire.py`、`tests/multimodel_acceptance/*fancam_exclusivity.py` | `tests/fancam/` |
| `tests/multimodel_acceptance/review_v3_*`、`fancam-v3.*-review-*.json` | `tests/fancam/reviews/` |
| `kpop/Views/{Import,Analysis,Practice}PlaceholderView.swift` | `kpop/Views/Import/ImportView.swift`、`Analysis/AnalysisView.swift`、`Practice/PracticeView.swift` |
