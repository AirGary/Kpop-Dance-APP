# 独立审核记录

第一至第十四轮（2026-11-19 至 11-26）已于 2026-12-22 移到 [../archive/review-rounds-01-14.md](../archive/review-rounds-01-14.md)。

## 第十五轮：直拍 v3.5 跨成员排他检查（2026-12-17 JST）

- 被审：`scripts/trophy/render_v3.py`（159981d，标签 `snapshot-20261217-01-fancam-v3.5-reacquire-wip`），A/B/C 的 v3.5 报告（2026-12-14）。未修改被审代码。
- 新增 `tests/multimodel_acceptance/check_fancam_exclusivity.py` 与 `test_fancam_exclusivity.py`。脚本重放 render_v3 的逐样本选框（与报告统计不一致则退出码 2），报告同框或 IoU ≥ 0.6 的跨成员冲突、重新选框明细、找回片段时间表。
- `pytest -q tests/multimodel_acceptance/test_fancam_exclusivity.py`：6 passed，退出码 0。
- tracker 模式（`--mode tracker`，A=member1-A-pose.json、B、C 的 pose）：冲突 0，退出码 0；三人 pose 检测框完全一致（1785 样本）。结果 `fancam-tests/exclusivity-tracker-20261217.json`（未跟踪）。
- full 模式（源片 fancam-tests/videoplayback.mp4，哈希一致；缓存在会话 scratchpad）：重放统计与 A/B/C v3.5 报告完全一致；冲突 5（均为 A 找回 vs C 跟踪，同框，71.37–72.37 秒），重新选框 9（全为 A 的找回样本 713–723，改选框与原框 IoU 0–0.24），退出码 1，real 142.46 s。输出含逐样本 `gapDecisions`（A 396、B 328、C 188 个补接/找回样本）。
- 结论：v3.5 找回存在已证实的跨成员冲突，未通过阶段 1。
- 逐段人工核对（独立验收代理，2026-12-17）：`review_v3_5_reacquire.py --render`、5 组和 13 组 `--zoom`、无参数生成 JSON，均退出码 0。157 段中 134 段逐样本，23 段抽样（255 样本未直接看图，以中心跳变检查推断）。错人 9（A 71.37–72.37 秒，C×5、E×4；验收 JSON 中写作 D，2026-12-18 按 r16 映射更正为 E：D＝白上衣浅绿短裤，E＝NOCTA 上衣黑长裤），混合 19，B/C 错人 0。冲突检查对落在未建档成员 E 上的错人不敏感，只能作为必要非充分条件。总控复看 `zoom-A-s706-747-p1.jpg` 确认错人。

## 第十六轮：直拍 v3.6 修复独立复核（2026-12-17 JST）

- 被审：`render_v3.py` 相对 159981d 的未提交修复（补段不改选、`--exclude-pose` 排他、`REACQUIRE_MAX_DIST`）。
- 由与实现分开的新代理审查，脚本 `review_v3_6_fix.py`，结果 `fancam-v3.6-fix-review-20261217.json`，图在 `fancam-tests/review-v3.6-20261217/`。所有命令退出码均为 0，`identityPass: true`。
- 身份：A/B/C 补段 903 个样本，错人 0、未查看 0、混合 21。差异：仅 A 删除 9 个样本（713、714、717–723），B/C 不变。A s706–747 逐帧对比 v3.5 / v3.6，确认该段已改为全景。
- 代码审查：第 1 项有效，对正常跟踪样本无影响；第 2、3 项在本片无效果。“不交给次优框”测试原本测不到对应的变异，总控已加强该测试并确认变异版失败。其余低级风险已记入 KNOWN_ISSUES。
- 总控复看 `zoomA-s706-747-p1.jpg`，与结论一致。

## 第十七轮：直拍 v3.7 找回上限与 D/E 种子独立复核（2026-12-18 JST）

- 范围：v3.7 相比 v3.6 新增的 170 个补段样本（A 35、B 29、C 106），五人互斥检查的 12 个冲突，D/E 身份种子。
- 结论：**身份通过**。错人 0、未查看 0；混合 25（A 3、B 1、C 21）。D、E 种子各抽 24 个跟踪样本全部正确（D 白上衣浅绿短裤，E NOCTA 上衣黑长裤）。
- 冲突：37.8 秒 A/D 合框（A 在 D 后）；39.6 秒 A 补接框实为 D（v3.6 已存在）；70.3、124.0、127.3–127.6 秒 B/C 正确，D 补接错。
- 报告核对：重新选框 0；B 遮挡数 61→64 是 3 个衣服判为遮挡的新找回样本（s465、s1749、s1750），另行看过，均为 B。
- 代码审查：中——上限只用不重叠的其他人框测量，合框情况没被衡量，是混合框的来源；低——C 上限下有 0.15% 其他人框；排除仍只用跟踪框；遮挡样本不进 `gapDecisions`。
- 产物：`tests/multimodel_acceptance/review_v3_7_limit.py`、`fancam-v3.7-limit-review-20261218.json`、`fancam-tests/review-v3.7-20261218/`（41 页）。总控复看冲突页与 C s873 页，结论一致。
