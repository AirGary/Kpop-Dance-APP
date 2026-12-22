# kpop翻跳 / Stage Lab

面向 K-pop 翻跳学习者的 iPhone 练习 App，当前重点是多人舞蹈跟踪和单人直拍（fancam）渲染。2026-12-08 从 Codex 迁移到 Claude。

当前进度：用户对《82MAJOR Trophy》灰帽舞者 v2 评价“85%通过”，要求保持主体大小、抑制镜头晃动并保留每个动作；Trophy v3.2 已在本机出片，待用户评分。练习室视频上 render_v3 v3.4 是第一算法基础；v3.5（ReID 重新找回）因 A 71.37–72.37 秒错人未通过；修复版 v3.6 独立身份验收通过（0 错人）；v3.7 放宽找回上限并加入 D/E 身份种子，C 全景 71.7→60.3 秒，独立验收 0 错人；v3.6/v3.7 已于 2026-12-22 按用户要求提交，12-22 已推送到 GitHub 分支 codex/multimodel-tracking-20261202，仍待用户看片验收。目标、状态和下一步以 `docs/PROJECT_STATUS.md`、`docs/DEVELOPMENT_BLUEPRINT.md` 为准。

## 接手时先读

1. `docs/PROJECT_STATUS.md`：项目状态，最新一节是当前进度。`docs/archive/` 是 2026-12-22 移出的旧记录，只在需要历史细节时查，接手不必读。
2. `docs/DEVELOPMENT_BLUEPRINT.md`：最高开发蓝本，路线变更直接改这里。
3. `docs/ROADMAP.md`：任务顺序和每项的验收标准。
4. `docs/coordination/REGISTRY.md`：各工作组的职责和历史交接记录。
5. 本机 `codex-history/INDEX.md`：需要旧对话细节时按标题查；它不是仓库状态来源。

目录结构、检查命令和**不能移动或修改的冻结文件**见根目录 `README.md`；文档索引见 `docs/README.md`。新文档放进 `docs/`，过期的移到 `docs/archive/`；直拍 v3.x 的代码放 `scripts/fancam/`，测试放 `tests/fancam/`。

## Codex 时期的分工

Codex 里用 4 个长期对话分工：00 总控（蓝本与集成）、01 身份跟踪（候选与安全补轨）、02 渲染取景（对照与导出）、03 独立验收（回归与校准）。在 Claude 里可以用子代理按同样的分工做，但验收要和实现分开，不能自己审自己。

## 规则

- 区分本地实验、技术回归和我的人工视觉验收。我给的百分比（如“85%通过”“75%”）是主观观感，不等于最终验收。
- 人脸辅助等实验默认关闭；不确定身份时优先回退全景，不能为了跟拍而换错人。
- 直拍要求：主体大小尽量稳定、动作和四肢清楚、减少抖动，人物远时放大。
- 保留未提交的改动和已冻结的参数／参考版本，不随意重跑覆盖。
- 版本标签使用 `snapshot-YYYYMMDD-NN-purpose`（Asia/Tokyo），保留原提交。
- 不提交、推送、上传或部署，除非我明确要求。
