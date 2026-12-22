# Stage Lab 项目状态

## 2026-12-18 直拍 v3.7：找回阈值改为按“最近的其他人”计算，加入 D/E 身份种子

用户先要求分析 C 在副歌退回全景的原因，然后授权“先改阈值规则，再给 D、E 生成身份种子”，并渲染 v3.7 和派独立验收。状态：Implemented、Locally Verified（独立身份验收通过，0 错人）、Committed（2026-12-22 按用户要求本地提交，未推送；视频、pose 等产物在未跟踪的 `fancam-tests/`，不入库）；未经用户看片。v3.4 仍是已提交的第一算法基础。

### 原因分析（C 的 v3.6 全景）

- 连续 0.5 秒以上的全景 16 段，共 62.3 秒。639 个丢失样本中 494 个是“距离超过上限”被拒。C 的上限取自身第 90 百分位，只有 0.20（A、B 约 0.25），50、128 秒等处 C 清楚可见、距离 0.21–0.22、其他人都在 0.5 以上，仍被拒。
- 另一类是 C 不在画面里（手持镜头只拍到部分人，如 117、170 秒），以及检测器漏检、合框（113–122 秒多为单框，174 秒后无框）。这类退全景是正确的，无法靠阈值解决。

### 改动

1. `reacquire_gaps` 的上限改为：本片中跟踪帧里与目标框不重叠的其他人框距离的第 1 百分位，减 0.06，上限 0.30（`REACQUIRE_NEG_PCTL`、`REACQUIRE_NEG_GAP`、`NEG_CONTAIN`；删除 `REACQUIRE_PCTL`）。所用上限写入报告 `track.reacquireLimit` / `reacquireNegLow`。本片 A 0.288、B 0.294、C 0.263。
2. D、E 身份种子：`export_member_samples.py --member D/E`（冻结 r16 映射，D 946、E 919 个样本；重导 C 与原文件逐字节相同）→ `extract_target_pose.py --stride 6` 生成 `fancam-tests/member-{D,E}-pose.json`。D＝白上衣浅绿短裤，E＝NOCTA 上衣黑长裤（独立验收各抽 24 个跟踪样本确认）。v3.7 渲染时排除其他四人。

### 结果（本机，2026-12-18）

| 成员 | 全景 v3.6 → v3.7 | 找回 v3.6 → v3.7 | 新增补段样本 | 人物占画面 cv |
|---|---|---|---|---|
| A | 45.4 → 41.6 秒 | 170 → 205 | 35 | 0.155 |
| B | 50.3 → 46.0 秒 | 271 → 303 | 29 | 0.173 |
| C | 71.7 → 60.3 秒 | 113 → 219 | 106 | 0.185 |

- 原有补段决定没有改动或删除，只有新增；重新选框 0。
- 单元测试：`test_render_v3_reacquire.py` 8 项 + `test_fancam_exclusivity.py` 6 项，共 14 项通过；两种变异（不减间隔、重叠框算作他人）各被一项测试抓到。`tests/multimodel_render` 另有 4 项旧测试失败，原因是读取 `~/Downloads/videoplayback.mp4` 被 macOS 拒绝（Operation not permitted），与本次改动无关。
- 五人互斥检查（`exclusivity-full-v3.7-20261218.json`）：重放与报告一致，**冲突 12，退出码 1**，全部是 A/B/C 与 D 之间。独立验收逐一判定：37.8 秒（A/D 找回）是 A 站在 D 后面的合框；39.6 秒 A 的补接框实际是 D（v3.6 已存在，非本次引入，记入已知问题）；70.3、124.0、127.3–127.6 秒是 B/C 正确、D 的补接错。
- 独立验收（新代理）：170 个新增样本全部看过，**错人 0、未查看 0**，混合 25 个（A 3、B 1、C 21，主要是 C 87.4–88.5 秒在 A 身后的 12 个）。结果见 `tests/multimodel_acceptance/fancam-v3.7-limit-review-20261218.json`，图片在 `fancam-tests/review-v3.7-20261218/`。总控复看了冲突页和 C 87.4 秒页，结论一致。
- 成片 `fancam-tests/member-{A,B,C}-v3.7.mp4`：720×1280、10709 帧。

### 剩余风险

- 放宽上限后混合框增多（新增样本的 15%，C 21/106）：上限只用不重叠的其他人测量，“目标加前面一人”的合框没被计入。不是错人，但镜头中心会偏到两人之间。
- C 的上限 0.263 离其他人距离较近：缓存特征重放显示 3333 个其他人框里有 5 个（0.15%）低于上限，只靠领先差和连续样本数挡住。
- 排除只用其他成员的跟踪框，不用她们的补接/找回框；D 自己的补接有 8 个样本落在 B、C 身上（只影响将来的 D 直拍）。
- A 39.6 秒约 0.2 秒补接框在 D 身上（v3.6 起就有）。

### 下一步

1. 用户看 v3.7 成片（C 重点看 45–53、82–94、124–131、159–173 秒）。
2. 已提交（2026-12-22，本地）；是否打快照标签、推送待用户决定。
3. 阶段 2：混合框定中心、补接帧也做排除、模糊上下边。

## 2026-12-17 直拍 v3.6：修复找回错人，独立身份验收通过

用户授权按三点修复 v3.5 找回逻辑。状态：Implemented、Locally Verified（独立身份验收通过）；`scripts/trophy/render_v3.py` 修改已随 v3.7 于 2026-12-22 本地提交（未推送）。尚未经用户看片验收，v3.4 仍是已提交的第一算法基础。

### 改动（`render_v3.py`）

1. 补接/找回帧的框若尺寸或位置不合理，记为未知（统计 `gapRejected`），不再改选邻近框。
2. `--exclude-pose`：传入其他成员的 pose 文件；找回时最佳框若是其他成员冻结跟踪框（或 IoU ≥ 0.6 的重复框），该样本直接拒绝，不交给次优框。
3. `REACQUIRE_MAX_DIST = 0.30`：找回距离的绝对上限。本片自身第 90 百分位为 0.20–0.26，其他成员最近 1% 为 0.32–0.40。

### 结果（本机，2026-12-17）

| 成员 | 全景回退 v3.5 → v3.6 | 重新选框 | 被拒补段 | 人物占画面 cv / p5 |
|---|---|---|---|---|
| A | 43.5 → 45.4 秒 | 9 → 0 | 13 | 0.162 / 0.40 |
| B | 47.5 → 50.3 秒 | 0 → 0 | 17 | 0.181 / 0.35 |
| C | 71.7 → 71.7 秒 | 0 → 0 | 0 | 0.195 / 0.31 |

- 与 v3.5 相比，取景框的唯一变化是删除 A 的 9 个错人样本（71.37–72.37 秒，该处改为全景）。B、C 的补段选框完全不变。第 2、3 项在本片没有触发，是为其他视频准备的保护。
- `check_fancam_exclusivity.py --mode full --exclude-others`：重放与三份 v3.6 报告一致，冲突 0，重新选框 0，退出码 0。
- 单元测试：`tests/multimodel_render/test_render_v3_reacquire.py`（5 项）与 `test_fancam_exclusivity.py`（6 项）共 11 项通过。尺寸拒绝和“不交给次优框”两项已用 v3.5 代码或变异代码确认会失败。
- 独立验收（新代理）：A/B/C 共 903 个补段样本，**错人 0、未查看 0**，混合 21 个（v3.5 的 19 个，加上 B 1668–1669 新看到的 E 从前方走过）。v3.5 只抽查的 255 个样本这次逐一看过；其余未变化样本沿用 v3.5 的逐帧结论，并抽查 71 个，结论一致。结果见 `tests/multimodel_acceptance/fancam-v3.6-fix-review-20261217.json`。
- 成片 `fancam-tests/member-{A,B,C}-v3.6.mp4`：720×1280、10709 帧、178.66 秒；`ffmpeg -v error` 完整解码无错误输出。渲染耗时 555 / 507 / 433 秒（含特征计算）。

### 剩余风险（独立代码审查，均为低级）

- 排除只覆盖有 pose 文件的 A/B/C；D、E 没有身份文件，仍可能被找回选中；补接帧不做排除。本片未触发。
- 补段帧的位置检查实际不生效（锚点就是它自己框的中心），只有尺寸检查。
- 补段框尺寸合格但衣服不符时记为遮挡，水平位置仍跟这个未核实的框；这类样本不在 `gapDecisions` 中，视觉审查看不到。本片为 0。

### 下一步

1. 用户看 v3.6 成片，重点看 A 的 70–75 秒。
2. 用户决定是否提交 v3.6 并打快照标签。
3. 之后进入阶段 2（取景质量：模糊上下边、混合框定中心、尺度稳定）。

## 2026-12-17 直拍 v3.5（ReID 重新找回）登记与安全复核

v3.5 在 v3.4 基线上加入可选的 `--reacquire`：r16 跟踪与双向补接都没覆盖的空档里，用 OpenVINO person-reidentification-retail-0277 与衣服颜色混合距离重新识别目标。代码在 wip 提交 159981d，本地标签 `snapshot-20261217-01-fancam-v3.5-reacquire-wip`（未推送）。2026-12-14 已对五人练习室视频的 A、B、C 渲染，产物在仓库内未跟踪的 `fancam-tests/`。状态：Implemented，未经身份验收，**不是基线**；v3.4 仍是第一算法基础。

| 成员 | 全景回退 v3.4 → v3.5（全片 178.66 秒） | 重新找回样本 | 人物占画面 cv | 人物占画面 p5 | 重新选框 v3.4 → v3.5 |
|---|---|---|---|---|---|
| A | 62.5 → 43.5 秒 | 170 | 0.155 | 0.41 | 0 → 9 |
| B | 75.7 → 47.5 秒 | 271 | 0.167 | 0.39 | 0 → 0 |
| C | 81.0 → 71.7 秒 | 113 | 0.195 | 0.31 | 0 → 0 |

以上是渲染报告里的数字，不是人工验收结果。v3.5 的找回片段只有抽查图，未经独立逐段核对。

### 阶段 0/1 安全复核（2026-12-17，本机）

- 新增独立验收脚本 `tests/multimodel_acceptance/check_fancam_exclusivity.py`：按 render_v3 的逻辑重放每个成员每个采样点的最终取景框，报告两人同时取景在同一检测框（或 IoU ≥ 0.6 的重复框）的冲突、重新选框明细和找回片段时间表；重放统计必须与渲染报告一致，否则退出码 2。合成数据单元测试 `test_fancam_exclusivity.py` 6 项通过。
- tracker 模式（只看 r16 自身选择，不需视频）对 A/B/C 运行：冲突 0，退出码 0。重放的 lost 与 v3.4 报告的 lost + bridged 一致（A 796、B 765、C 827）。
- full 模式（v3.5 补接 + 找回）：用户把源片复制到 `fancam-tests/videoplayback.mp4`（sha256 f2aa1bc6… 与 pose 一致）。重放统计与三份 v3.5 报告逐项一致。**发现 5 个跨成员冲突，全部在 A 的找回片段 71.37–72.37 秒**：A 的找回框被尺寸检查判为异常，改选了其他框，这一步不经 ReID。9 次重新选框全在这 1 秒内，其中 5 次落在 C 的跟踪框上（同一框），另外 4 次跳到与原找回框不重叠的其他人。该处 A 的取景在约 1 秒内在多人之间跳动，按蓝本属于错人风险。耗时 142 秒（两遍解码 + ReID），结果 `fancam-tests/exclusivity-full-20261217.json`（未跟踪），退出码 1（有冲突）。
- 独立验收（与实现分开的代理，只依据源片帧判断）核对了 A/B/C 全部 912 个补接/找回样本、157 段：134 段逐样本看过，23 段只看了首中尾加抽样（另有 255 个样本没直接看图，靠框中心跳变检查推断无换人）。结果 `tests/multimodel_acceptance/fancam-v3.5-reacquire-review-20261217.json`，脚本 `review_v3_5_reacquire.py`，图在 `fancam-tests/review-v3.5-20261217/`。

| 成员 | 补接 正确/错人/混合 | 找回 正确/错人/混合 |
|---|---|---|
| A | 220 / 0 / 9 | 155 / **9** / 3 |
| B | 62 / 0 / 2 | 264 / 0 / 0 |
| C | 72 / 0 / 3 | 111 / 0 / 2 |

- **错人**：只有 A 的 71.37–72.37 秒（9 个样本，全部是重新选框）：5 个在 C 身上，4 个在 E（NOCTA T 恤；验收记录原写作 D，按 r16 映射应为 E，2026-12-18 更正）身上，而 A 在画面最左侧清楚可见。冲突检查只抓到落在 C 上的 5 个，落在未建档成员 E 上的抓不到。总控已目视确认放大图。
- **混合**（框套住两人，取景中心偏）：19 个样本，分布在 A 37.9、39.5–39.7、74.4、149.7–150.8、158.5–158.9 秒，B 100.6、123.3 秒，C 82.2、88.6–88.8、113.3、147.4 秒。
- **阶段 1 结论：v3.5 未通过（有可见错人）。** 根因是找回帧被尺寸检查改选时不再验证身份。找回本身（不经改选的样本）在三人身上没有发现错人。`--reacquire` 默认关闭，现有默认渲染不受影响。
- 已知代码风险（静态阅读）：找回逐成员独立计算，无跨成员排他；接受阈值取目标自身距离的第 90 百分位，无绝对上限；找回的框若被尺寸检查判为异常，会改选离中心最近的其他框，这一步不再过 ReID。

### 下一步

1. 修复（待用户授权）：补接/找回帧禁止被尺寸检查改选，异常时改为“遮挡/未知”；找回时排除其他成员已占用的框（五人联合排他）；加绝对距离上限。
2. 修复后重跑 `check_fancam_exclusivity.py --mode full`（要求 0 冲突、0 重新选框）和独立逐段核对（要求 0 错人）。
3. 混合框另作取景问题，归入阶段 2（多人框时用关键点或分割定中心）。
4. 安全复核通过前不推进 v3.5 为基线。

## 2026-12-11 直拍取景算法 v3.4 定为第一算法基础

用户在五人练习室视频（`videoplayback.mp4`，2560×1440，59.94fps，178.66 秒，无音轨）上，对开场最左成员 A（白外套、棕短裤）的 r16 vs v3.4 对比评价“有了非常大的改善”，并要求将本次修改提交到 GitHub，升级为第一算法基础。用户评价是主观观感，不等于最终验收；Stage 保持 In Progress。

### 基线内容

- 身份跟踪：沿用已冻结的 r16 五人映射（`scripts/fancam/export_member_samples.py` 导出成员样本），不使用 EdgeTAM，不改变身份判定。
- 姿态：`scripts/trophy/extract_target_pose.py --samples … --stride 6`，以跟踪框引导 RTMDet + RTMPose 全身关键点。
- 取景：`scripts/trophy/render_v3.py`（基线提交 59b1375）。
  - 按躯干与肢段估计全身高度，确定裁切尺度；尺度约 1 秒平滑，中心约 0.18 秒平滑，关键点留在画面内。
  - 遮挡时用衣服外观判断，保持尺度、不跳到前面的人。
  - 跟踪空档补接（bridge_gaps）：前后双向 IoU 追随落在同一人且衣服匹配才补；否则回退全景，长空档前后缓入缓出。
  - 裁切上下限按源视频高度比例（0.5–1.3 倍），适配 720p 与 1440p 源。

### 验证（2026-12-11，本机 Mac，worktree 59b1375，Locally Verified）

| 指标 | r16 成片 | v3.3 | v3.4 |
|---|---|---|---|
| 全景回退秒数 | 72.7 | 62.5 | 62.5 |
| 人物高度占画面 中位 / cv / p95 | — | 0.93 / 0.29 / 1.31 | 0.61 / 0.17 / 0.72 |
| 关键点超出画面帧数（962 帧有姿态） | — | 247 | 3 |

- v3.4 输出 720×1280、10709 帧、178.66 秒；`ffmpeg -v error -f null` 完整解码通过；渲染 357 秒，姿态提取 835 秒。
- 补接 230 个样本（44 段）；超过 1 秒的 7 段（25.0–26.2、52.1–55.0、84.2–86.8、101.8–102.9、105.3–107.3、126.2–127.4、149.7–150.8 秒）各抽 3 帧，均为成员 A。12 帧对比抽样未见换错人。抽样不是逐帧验收。

### 已知限制

- 剩余约 62.5 秒全景回退来自 r16 跟踪器无身份（主要 45–52、113–123、128–134、168 秒至结尾），需改进身份跟踪本身，取景层无法再减少。
- 只在成员 A 一人、一段视频上验证；其他成员与其他视频尚未验证。
- 成片、姿态 JSON、报告位于本机 `~/Desktop/fancam-tests/`，不入库。

## 2026-12-08 灰帽舞者单人直拍细化中

用户对《82MAJOR Trophy》灰帽舞者 v2 评价“85%通过！就是这个意思，完成度很高了”，并要求继续细化。当前目标是让舞者在画面中的大小尽量稳定，远离镜头时适当放大，压低源视频镜头晃动造成的构图变化，并尽量完整看清舞蹈动作与四肢。v2 获阶段性认可，尚未最终验收；Stage 保持 In Progress。

### 已完成内容

- 保持原有多人跟踪模型和规则设置。包含 C-BIoU、SAM 2.1 缺口实验，以及默认关闭的人脸辅助局部重接，不因本次取景细化改变身份判定。
- 本机已导出《Trophy》灰帽舞者 v2，使用 194 个横向人工位置、270×480 固定裁切、4484 帧、186.833 秒。完整解码通过，原 AAC 音轨哈希匹配。遮挡位置有根据相邻动作估计的锚点，因此这是人工引导的本片直拍结果，不等于自动模型全片锁定结果。
- 独立抽查 32 个时刻，复核 44.25–46 秒遮挡前后仍跟同一人、54.5 秒重新居中、161–162 秒穿过灰衣舞者身后后接回。113.5–114.25 秒舞者触及或越过原片左边缘，原片限制了可见范围。抽样不是逐帧验收。
- 仓库内新增 `tests/multimodel_render/trophy_locked_camera.py`，是 43–46 秒、72 帧的模板跟随取景实验。它用于展示遮挡期间保持目标位置的局部效果，不是全片生产跟踪器。

### 下一步

1. 依据原片可见人体范围和已确认目标位置，估计目标显示尺度，区分镜头远近变化与舞者蹲伏、伸展等动作。
2. 对构图中心和尺度变化做平滑，减少源镜头抖动，同时给手、脚和大幅动作保留空间。
3. 在 8–9 秒快速横移、43–46 秒遮挡、54.5 秒重新入画、113.5–114.25 秒原片边缘、139 秒和 150.5 秒动作幅度、160–162 秒交叉等片段核对 v3。
4. 导出后检查全片解码、原音轨与同步，量化人物画面尺度变化，并人工复看舞蹈动作是否被裁切。

当前 v2 和后续实验视频位于本机 Codex visualization 目录，不是 Git 仓库内容。源视频、源帧和模型权重仍由本地资源管理。

## 2026-12-04 Trophy 灰帽舞者直拍

本地成片 `Trophy-gray-cap-solo-v2.mp4` 以 194 个标注位置引导固定 270×480 取景，部分遮挡位置根据前后动作估计。全片 4484 帧、186.833 秒，完整解码通过，原 AAC 音轨哈希一致。独立抽查 32 个时刻，确认 44.25 秒遮挡后跟回同一人，54.5 秒重新居中，161–162 秒穿过灰衣舞者身后后接回。113.5–114.25 秒目标触及或越过源画面左边缘。用户于 12 月 8 日给予整体效果 85% 阶段性认可；自动模型的全片身份准确率尚未验证。

## 当前开发入口（2026-11-24）

2026-11-26 用户授权完善人脸重接规则。实验分支允许连续至少四个采样点的排他人脸匹配，加上双向唯一的人体框连续和段内外观一致性，替代缺失的近邻冻结全身外观参考。原有分配、全局匿名轨迹隔离及不确定时全景回退保留。首轮仅对 2 号样本 530–533 验证，默认关闭。跟踪、审核、渲染三组已派发，等待固定版本与独立复核。

2026-11-26 人脸辅助第二轮诊断完成。53–55 秒内五条旧匿名轨迹均存在跨时段身份冲突。2 号在样本 530–533 连续四点达到原人脸门槛。第三轮已派发，限定验证这四点能否作为独立局部短轨，保留现有阈值和排他检查，独立复审通过后再决定是否出对照片。

人脸辅助首轮真实回测：44–56 秒的 120 个采样点保留全部 71 个原分配，529 个缺点新增 0 个。11 个留出锚点仅 3 号的两个样本成功判定，均与冻结锚点一致。未达到改善门槛，暂不重渲染。第二轮已派发，优先诊断 53–55 秒散开后的轨迹缺失和冲突拒绝，再复核是否存在可安全接回的候选。

2026-11-25 用户批准本地人脸辅助跟拍，阶段进行中。范围为集合后断轨重接，结合人脸、人体轨迹和全身外观，仅本地、同一视频、特征只留内存，实验开关默认关闭。先以 44–56 秒验证能否更快接回且无新增错人，分工见[协调记录](coordination/REGISTRY.md)。同服装原片验收待样本。

2026-11-25 五人测试：以原片第 0 帧为准，从左到右编号 1–5，分别为白外套棕短裤、深色无袖上衣深蓝短裙（B）、蓝外套白裙、白短袖浅绿短裤、白印花上衣黑长裤。对应原跟踪 ID 0–4。2 号复用 r16，1、3、4、5 号全片已生成。五支视频均完整解码并核对 5360 帧和文件哈希。依编号回退时长为 72.73、71.93、76.63、73.67、79.27 秒。新增四支待人工验收身份与构图。

2026-11-25 人工反馈：用户观看 B 的 r16 全片后评价“整体还行，符合最终预想的75%”。75% 为用户对整体观感的主观评价，具体待改片段及原因尚未确认。阶段继续进行。

2026-11-25 汇总：B 的 r16 全片技术回归与独立复审通过，阶段仍在进行中。全片 178.67 秒、5360 帧，可完整解码。五人原映射均保留，仅 B 新增 60 点，无重复占用。前 36 秒与 r15 候选逐像素一致。相比 r10 增加 5.60 秒跟拍，无新增回退，仍有 15 段回退共 71.93 秒。下一验收项是 B 全片人工观看，重点检查 36–37.43 秒的构图过渡及回退段。其余四人的成片视觉验收待做。详见[渲染交接](coordination/render.md)和[独立审核](coordination/review.md)。

最新人工反馈：用户观看同步对照后明确表示“右边的结果很好”。记录为 r15 候选在 27–36 秒的短片效果获用户认可，冻结该版本作为后续回归参考。该反馈不是全片、盲测或整个 Stage 验收，也不冒充逐帧身份真值标注。短片效果门禁解除，当前 Active Task 转为全片回归准备：保留五人既有映射，核查重复占用和 12 条冲突风险，再分配真实全片验证；不得将匿名轨迹直接推广为可信身份。

2026-11-20 视觉检查证据：总控完成 36 个同步时点的 agent 静态抽样，独立审核组完成 19 个时点复核；未见明确换人，29–33.5 秒存在前景遮挡。此抽样与上方用户对短片效果的认可分别记录。新增几何取景区间为 [29.233333, 34.833333) 秒，共 168 帧；未新增逐帧真值标注。证据路径见协调登记最新节。

最高开发蓝本为 [DEVELOPMENT_BLUEPRINT.md](../DEVELOPMENT_BLUEPRINT.md)，后续路线变更直接更新该文件。多模型舞蹈直拍 Stage In Progress，当前 Task 为第 2 步对照与验收闭环。C-BIoU 和 SAM 2.1 已真实运行；短缺口轨迹比较完成，动态成片、全片回归及盲测未验收。全片候选存在 12 条多身份锚点冲突；渲染对照参数一致性待复核。2026-11-19 用户批准总控、跟踪、渲染、独立验收四会话并行结构，写入边界在蓝本，路由在 [协调登记](coordination/REGISTRY.md)。下文较早路线按历史记录保留，不代表当前任务已验收。

本轮恢复后完成：历史 r13/r14 漏传 `inferred_times` 已修复，固定片段的拒绝检查已接入实际比较/渲染入口并通过独立复审。跟踪 19 项、渲染 3 项及独立补充 6 项测试通过；四组前 1080 帧几何与各自全片一致。r15 四版真实短片已顺序生成并完整解码：每版 38 秒、540×960、30fps、1140 帧；8 次 decode/probe 全部退出 0。总控与审核组均复核 133 项输入/代码哈希及 4 份媒体哈希。编码流程耗时 41.917 秒，Python 峰值 RSS 299.7 MiB（不含 ffmpeg）。基线回退 230 帧，候选版 62 帧，减少 168 帧即 5.6 秒；三候选文件逐字节相同，组合无额外收益。该差值尚非人工确认的正确跟拍时长。

当前为“短片效果获用户认可、全片回归待完成”，Stage 仍 In Progress。源片无音轨，音轨保留与同步未验证。资源已释放，未提交、推送、上传或部署。播放入口见 [渲染报告](coordination/render.md)，审核证据见 [审核记录](coordination/review.md)，调度见 [协调登记](coordination/REGISTRY.md)。

## 项目名称与目标

Stage Lab 是面向 K-pop 翻跳学习者的 iPhone 练习 App。当前最高优先级是先完成一个真实人物检测、目标追踪、姿态与动作分解的可体验 AI Demo，再逐阶段迁移云端并扩展为可上架商品。

## 当前可运行状态

- SwiftUI App 已在 iOS 26.5 Simulator 目标完成无测试构建；Xcode 26.6 的测试观察器仍会触发 CoreSimulator 服务崩溃，需要后续环境复核。
- 本地导入、视频副本、播放练习、本地 FastAPI、可恢复上传客户端和 Demo 分析界面已存在。
- Google Cloud Stage 5B 基础已于 2026-07-16 部署到 `stage-lab-dev-gary-202607` 的新加坡区域。
- 线上 API：`https://stage-lab-api-rf222fhruq-as.a.run.app`。
- 线上 `/health` 返回 `{"status":"ok","environment":"cloud"}`；开发令牌访问受保护接口返回 `401`。
- 本地真实 AI Worker 已能完成视频预检、RTMDet-m/ByteTrack 候选检测、RTMPose-m 目标姿态、基础动作分段和 Analysis Package 输出；iOS 练习页已消费结果包，当前仍是本地真实 AI Demo，不是完整商品化分析。

## 当前阶段与状态

**阶段：Stage 5B 云端数据基础已完成；Stage 6 Task 9 与竖屏全身跟随已完成待人工验收。保守混合 Re-ID Task 1（身份簇）、Task 2（确认状态机与可恢复 checkpoint）、Task 3（iOS 确认界面）和 Task 4（真实本地验收）均已完成。2026-08-17 经用户确认，新增“高精度成员 Fancam 锁定”任务：RTMDet-m + BoT-SORT + OSNet-AIN x1.0 + RTMPose WholeBody + 低置信确认 + 全身竖屏裁切；本任务不启用云端 GPU、账号或生物特征人脸识别。**

**2026-08-18：用户确认当前最高优先级改为 macOS 独立成员 Fancam Demo。必须先在高清原片上以可量化基准选定检测、Re-ID、跟踪与身份融合组件，并渲染通过人工观看的全身竖屏成员 Fancam；iOS、云端和移动端推理适配全部后置。权威产品基准见 `docs/PRODUCT_DESIGN.md`。**

**项目分期（2026-08-18 用户确认）：阶段 1 为 macOS 成员 Fancam Demo，证明一套组件组合可达到最终成员直拍效果；阶段 2 仅在阶段 1 验收后，将稳定链路适配进入 iOS。**

**阶段 1 计划（2026-08-18）：`docs/superpowers/plans/2026-08-18-macos-member-fancam-demo.md`。范围为高清原片 macOS 基准、匿名本地真值、组件评分与选择、全身 Fancam 渲染和独立验收；不包含 iOS、FastAPI、云端、移动端部署或面部身份特征。技术方案：RTMDet-m、0277 Re-ID、WholeBody 与现有跟踪器作为首个基准候选；候选组件必须通过真实基准、供应链与隐私门禁，不能按名称或理论指标直接进入 Demo。验收：无错误自动锁人、稳定 9:16 全身成片、低置信确认/回退以及人工观看确认。状态：计划已完成，等待用户审阅后实施。**

用户决定测试版 Demo 暂不实现任何面向用户的账号登录，并将下一阶段改为本地真实 AI 最小闭环。Stage 6 先在 Mac 运行真实 Worker，用一条 `82MAJOR Trophy` 视频完成“检测候选舞者 -> 用户选人 -> 目标追踪与骨架 -> 动作分段 -> App 成品播放器”的闭环；本地验收后再迁移同一 Worker 到 Google Cloud。

### 阶段范围

- 包含：本地 FFprobe/FFmpeg、RTMDet-m、ByteTrack、RTMPose-m、基础节拍、真实候选舞者、目标聚光、可开关骨架、动作时间轴、结果包校验与离线练习。
- 不包含：Sign in with Apple 或其他用户登录、云端 GPU、音乐语义段落、大模型教学文案、付费、APNs、CloudKit。
- 首轮样本：用户已有的 `82MAJOR Trophy` 视频；通过后再扩大到 3 条和 20 条基准视频。
- 设计文档：`docs/superpowers/specs/2026-07-16-stage-6-local-real-ai-vertical-slice-design.md`。

### 阶段开始确认记录

- 2026-07-16：用户明确确认“完成并部署云端基础”。
- 成本边界：Cloud Run 最小实例 0、最大实例 1、1 CPU、512 MiB；不创建 GPU；预算 JPY 1,000/月，仅发送告警，不是硬停机上限。
- 2026-07-16：用户确认采用低成本 Firebase Authentication 初始化方案；不开启邮箱、手机或匿名登录，仅使用两个临时 Custom Auth 身份完成隔离测试。Identity Platform 初始化不可删除，已采用 Terraform `prevent_destroy` 防止误操作。
- 2026-07-16：用户要求测试版 Demo 暂不加入账号登录，把真实舞蹈视频 AI 分析和动作分解成品形态设为最高优先级。
- 2026-07-16：用户确认本地 Worker 优先方案、单视频验收、两阶段分析、聚光 + 可开关骨架 + 时间轴、基础节拍范围、结果格式、错误恢复与回退边界。
- 2026-07-16：用户确认并合并 Stage 6 书面规格，允许进入实施计划阶段；尚未安装 AI 依赖或修改产品代码。
- 2026-07-16：用户确认首版模型基线为 RTMDet-m + ByteTrack + RTMPose-m；接口必须可替换，Analysis Package 保持稳定，实施前核对代码与权重商业许可证，首版不使用 VideoMAE 或视频大模型替代逐帧追踪。
- 2026-07-16：用户回复“已合并并确认实施计划”，Stage 6 正式进入实施；首个执行范围仅为 Python 3.11、FFmpeg、模型来源/许可证和单帧真实推理门禁，不启用云 GPU、不改产品 UI。
- 2026-07-17：用户回复“已合并验收记录，确认开始 Task 2”，允许实现本地分析状态/DTO、原子文件仓库、owner/job 隔离工作区和 Job compare-and-set；不读取真实视频内容、不运行 AI、不修改 iOS UI、不创建云资源。
- 2026-07-17：用户回复“PR #11 已合并，确认开始 Task 3”；PR #11 合并提交 `72da1c4` 已核实。Task 3 仅实现合成素材驱动的 FFprobe 媒体预检和最高 720p/30fps、只降不升的 FFmpeg 分析代理；不读取用户视频、不运行人物模型、不修改 iOS、不创建云资源。

## 已完成阶段

- Stage 0：iOS 工程基线。
- Stage 1：本地域模型与项目持久化基础。
- Stage 2：本地 FastAPI、所有权隔离和稳定 API 合约。
- Stage 3：iOS 本地 API 接入。
- Stage 4：本地视频压缩、断点续传和上传恢复。
- Stage 5A：Cloud Run 与 Artifact Registry bootstrap。
- Stage 5B：Firebase Auth、Firestore、私有 Storage、真实双身份隔离与成本门禁。
- Stage 6 Task 1：本地 AI 隔离运行环境、模型/依赖供应链门禁与真实单帧推理。
- Stage 6 Task 2：持久化分析合约、owner/job 隔离工作区、原子文件仓库与 Job compare-and-set。
- Stage 6 Task 3：确定性媒体预检与最高 720p/30fps、只降不升的原子分析代理。
- Stage 6 Task 4（代码部分）：RTMDet-m 可替换检测器适配器、ByteTrack 风格多人关联、候选排序、归一化摘要和代表图发布 Worker。
- Stage 6 Task 5：本地 FastAPI 两阶段编排、持久 Job 仓库、上传完成到候选列表、重启恢复和目标选择幂等键。
- Stage 6 Task 6（代码部分）：iOS 真实分析 API 客户端、轮询状态模型、候选舞者选择、代表图安全 URL、目标选择幂等键和结果元数据落盘字段。

### 当前进行中的任务

#### Task：保守混合 Re-ID（Task 4 已完成）

- 目标：将同一舞者的轨迹碎片保守合并，快速位移、长遮挡或换位不确定时暂停并请求用户确认，避免错误锁定其他舞者。
- 技术边界：仅使用现有 RTMDet-m、ByteTrack 和 RTMPose 的全身外观/姿态/时序描述；不引入新模型、云端、账号或 Analysis Package schema 变化。
- 数据流：片段描述 -> 身份簇 -> 高置信自动合并或 `awaitingConfirmation` -> 用户 `same` / `different` 决定 -> 从检查点恢复或完整画面回退。
- 成本与隐私：仅本机 CPU 与当前 Job 临时目录；不保留人脸嵌入、不上传、不训练、不提交用户媒体。
- 验收：真实本地样本中候选不再暴露大量碎片；所选舞者轨迹覆盖至少 80% 可见时长；不确定时必须确认或回退。
- 规格：`docs/superpowers/specs/2026-08-04-conservative-hybrid-reid-design.md`。
- 实施计划：`docs/superpowers/plans/2026-08-04-conservative-hybrid-reid.md`。计划拆为身份簇、可恢复确认状态机、iOS 确认界面、真实本地验收四个独立 PR；真实视频验收仅在 Task 4 执行。
- 2026-08-04：用户确认开始 Task 1。当前范围仅为本地 Worker 的确定性身份片段、保守聚类、候选上限与代表图选择；FastAPI 状态机、iOS 界面、云端、账号及 Analysis Package v1 均不在本 Task 修改范围。
- 2026-08-04：Task 1 已完成并由用户验收。Worker 从每条已完成/活动轨迹生成仅 Job 私有的全身 HSV/边缘/时序描述，按高置信合并、确认区间和拒绝区间生成身份簇；候选卡按簇聚合且最多 8 个。已修复身份簇候选到目标分析的全部已接受片段映射；无姿态描述采用更严格的 `0.93` 自动合并门槛；每条轨迹只保留最多六个确定性抽样帧（含首尾），代表图按时间取首/中/尾；内部 JSON 原子持久化且拒绝非有限数值。`analysis/identity-clusters.json` 保持 Job 私有，未改变 API、iOS 或结果包。最终独立审查无 Critical/Important 问题。验证：Worker 聚焦 `18 passed`；`./scripts/verify-local-ai.sh` 为 `104 passed`，CPU 模型探针通过；`./scripts/verify-backend.sh` 为 `210 passed, 1 skipped`，1 条既有 Starlette/httpx 弃用警告。
- 2026-08-04：用户已确认 Task 2 分支范围；当前实施只覆盖 Worker 片段 checkpoint、`awaitingConfirmation` FastAPI 状态机、私有确认/决定持久化与恢复测试。不会修改 iOS UI、增加模型/云端/账号或改变 Analysis Package v1 五成员格式。初始 RED 证据：`test_identity_confirmation.py` 因 `IdentityConfirmationResponse` 尚不存在而在收集阶段失败。审查修补 RED 证据：合成簇 `[1, 3]` 在确认带 `1 -> 2` 前错误地产生 fragment `3` checkpoint，持久 decision 精确重放保持 `awaitingConfirmation`，旧 `_analyze` task 未结束时确认导致续跑丢失；已各自新增回归。最终 Important 修补：repository 以前只能读取最后一个 decision，且 Job record 与 `analysis-state.json` 在崩溃时可能分别为 `queued` / `awaitingConfirmation`；现在按 confirmation ID 查找历史 decision，并在恢复时基于 pending confirmation/decision 收敛两份记录后再调度。合成 smoke 现通过实际私有 GET/POST confirmation 链，不使用视频或模型。复审修补：历史 c1 的精确重放在 c2 仍 pending 时只返回历史成功结果，绝不触碰 c2；恢复逻辑不会因为历史 decision 重新安排 `resultReady` job；若 pending c1 已有 durable c1 decision，恢复会在重新调度前原子清除 `identity-confirmation.json`。第三轮修补：`resume_pending` 现在仅在 Job record 和 `analysis-state.json` 都属于显式白名单 `{queued, analyzing, awaitingConfirmation}` 时继续目标分析；`failedRecoverable`、`importing`、`cancelling` 等非运行态即使存在历史 decision 也保持原状。GREEN/验证证据：`./scripts/verify-backend.sh` 在本 worktree 为 `227 passed, 1 skipped`；confirmation/coordinator 聚焦为 `22 passed`；synthetic smoke 为 `1 passed, 1 skipped`；Worker 确认与检测聚焦为 `9 passed`，各命令均有一条既有 Starlette/httpx 弃用警告。主检出与本 worktree 均无未跟踪的 `.local-ai/venv/bin/python` 可复用；未运行 bootstrap，因此未创建模型、云资源或样本媒体。
- 2026-08-04：Task 2 最终独立审查通过（0 Critical / 0 Important / 0 Minor），代码状态改为“待用户验收”。尚未推送、创建 PR 或合并；完整 `verify-local-ai.sh` 仍因缺少本地忽略运行时而未执行，真实样本验收保留给 Task 4。
- 2026-08-04：用户验收 Task 2，正式标记为“已完成”。草稿 PR #34 已于同日合并至 `main`，合并提交 `8c70e8e`。Task 3（iOS 确认界面）尚未开始，需单独确认范围。
- 2026-08-04：用户确认开始 Task 3。范围为 iPhone 17 Pro Max（iOS 26.5）的全屏身份确认页、受保护图片加载、稳定幂等决定提交与轮询恢复；不修改后端、模型、云端、候选布局或 Analysis Package v1。已确认设计与实施计划分别为 `docs/superpowers/specs/2026-08-04-reid-task3-ios-confirmation-design.md`、`docs/superpowers/plans/2026-08-04-reid-task3-ios-confirmation.md`。
- 2026-08-05：Task 3 首个可验证检查点完成：客户端可读取/校验确认载荷、提交 `same`/`different` 的稳定幂等请求；模型在 `awaitingConfirmation` 时停止轮询并全屏呈现确认页，成功后恢复轮询，失败时保留页内重试。指定 iPhone 17 Pro Max（iOS 26.5）运行 `verify-ios.sh` 退出码 0；Task 仍进行中，尚未进行独立审查、PR 或验收。
- 2026-08-05：Task 3 代码完成、待用户验收。全屏确认页具备受保护图片/占位、时间范围、same/different 可访问控件、提交禁用与取消/传输失败后重试；仅在 UI 测试启动参数下提供内存 fixture。最终 `verify-ios.sh`（iPhone 17 Pro Max，iOS 26.5）退出码 0，`git diff --check` 通过；尚未推送、创建 PR 或合并。
- 2026-08-05：Task 3 最终独立审查通过（0 Critical / 0 Important / 0 Minor）。UI fixture 经 `RootView -> DancerPickView -> fullScreenCover` 覆盖两张占位、失败提示与按钮恢复；`verify-ios.sh` 的测试、Staging 构建与 Release Simulator 构建均退出码 0。状态保持“待用户验收”，未推送、创建 PR 或合并。
- 2026-08-05：用户验收 Task 3，正式标记为“已完成”。草稿 PR #36 已于同日合并至 `main`，合并提交 `8bd14cf`。
- 2026-08-05：用户确认开始 Task 4。范围仅为本地真实样本的非敏感自动验收指标、脚本化 `same` / `different` 确认链和持久验收记录；不会提交样本媒体、结果包、模型、令牌或本地工作区，也不会启用云端、账号或新模型。Task 状态为“进行中”；仅当规定自动门禁实际通过后才可改为“待用户验收”。
- 2026-08-05：Task 4 初始运行时预检发现 `backend/.venv/bin/python` 缺失、系统 Python 没有 `pytest`；随后恢复忽略的本地运行时（固定 `setuptools 80.10.2`）并完成聚焦 smoke RED/GREEN：先因新增 `_acceptance_metrics` 未定义而失败，最小实现后为 `4 passed, 1 skipped`，另有 1 条既有 Starlette/httpx 弃用警告。首次真实 smoke 使用默认 stride 6，目标 CPU Worker 在轮询边界内仍为 `analyzing`，没有错误或 ZIP；未将其误报为通过。
- 2026-08-14：根因确认是 180 秒源视频在 CPU stride 6 下的目标姿态吞吐超出验收窗口。沿用本地 Demo 的既有 `LOCAL_AI_FRAME_STRIDE=30` 受控复测通过：真实 smoke `1 passed in 155.07s`，身份簇数 `8`（上限 `8`）、所选簇可见时长 `63.0s`、已接受片段覆盖率 `1.0`、确认边界 `99`、结果 ZIP 精确为五个 v1 成员；每个遇到的确认边界均在 ZIP 产生前暂停，且 pending 及后续 fragment 没有提前生成 pose checkpoint，并经 `same` 恢复。脚本化 `same` 和 `different` 均已生成 hash-validated v1 ZIP。完整门禁：本地 AI `107 passed`、后端 `231 passed, 1 skipped`、iPhone 17 iOS 26.5 Simulator 的测试与 Staging/Release 构建退出码均为 0。Task 状态改为“待用户验收”；真实媒体 Simulator 的私有裁切、same 恢复与 different 完整画面回退仍待人工视觉确认，不能由 fixture UI 测试替代。
- 2026-08-14：用户验收 Task 4，正式标记为“已完成”。真实媒体的 Simulator 人工视觉确认仍作为已知的非自动验证项保留，不宣称已执行。
- 2026-08-14：按后续验证计划在 iPhone 17 Pro Max（iOS 26.5）Simulator 走完真实 iOS 导入、受管压缩上传、候选选择与目标分析。App 路径得到 8 个候选簇/124 个片段并直接进入 `resultReady`，未显示确认页。随后复核发现该结果并非没有不确定边界，而是所选最长片段位于 99 条 `awaiting_confirmation` 边界的后端，旧 Worker 只向前检查而跳过了反向边界。此结果不能证明私有裁切、`same` 恢复或 `different` 全画面回退；修复与重新验收条件记录在 `docs/KNOWN_ISSUES.md`。不将模拟或运行时注入误报为真实 Worker 行为。
- 2026-08-17：用户确认实施 Member Fancam 修复。iOS 练习页改为安全区全屏舞台与紧凑底部控制；全身镜头以可靠鼻部与双脚踝计算 9:16 竖屏裁切，缺失全身关键点时回退完整画面；骨架改为解剖连接而非按 JSON 顺序连线；裁切时间轴使用真实分析时间戳。Worker 根因复核发现真实结果的 99 条 `awaiting_confirmation` 边界在所选最长片段的反向，旧调度器会跳过这些边界并只生成 11–74 秒轨迹；现已改为在反向不确定边界暂停并请求确认，未自动合并身份。验证：iOS 全量 `kpopTests` 与 Debug Simulator 构建通过；`verify-backend.sh` 为 231 passed、1 skipped；`verify-local-ai.sh` 为 Worker 108 passed，模型探针通过。新 Debug App 已安装并以新本地配对环境启动于 iPhone 17 Pro Max（iOS 26.5）。当前状态：等待真实人工 Simulator 重新导入和视觉验收；未提交或推送。
- 2026-08-17：真实 Simulator 重新导入后出现 `analysis_runner_failed`。根因不是模型或上传：反向确认所需的 fragment 42 不在公开前 8 个候选簇中，旧 Worker 没有为它写入私有确认代表图，导致确认载荷构造失败。现已为每个 Job 私有身份片段写入三张受保护确认裁切，并让确认流程直接使用这些裁切；候选列表仍只公开前 8 名。回归测试新增“未展示候选的确认图”覆盖；`verify-local-ai.sh` 为 Worker 109 passed、模型探针通过，`verify-backend.sh` 为 231 passed、1 skipped。经用户授权已清理旧临时 Demo Job，重启本地服务和 iPhone 17 Pro Max（iOS 26.5）Debug App，等待新的真实人工导入验证；未提交或推送。

#### Task：Stage 6 Task 4 真实候选舞者（真实样本门禁已通过）

- [x] 纯逻辑测试覆盖短时遮挡、时间单调性、归一化框、单帧唯一分配、候选排序和短轨迹过滤。
- [x] 检测器接口隔离 RTMDet-m，输出只包含人物框和置信度；MPS 兼容性错误仅允许一次 CPU 回退。
- [x] Worker 消费 Task 3 代理，按轨迹生成候选摘要，并为可读图像帧写入三张去元数据 JPEG 代表图。
- [x] 使用 `.local-ai` Python 3.11 环境和用户指定的 `82MAJOR Trophy` 视频运行真实检测门禁：6 个候选、6 组代表图完整、分析代理生成成功；结果仅保存在 `/tmp`。
- [x] 完成 Worker 全量回归、模型设备/耗时/候选数量记录，并将采样策略和结构化 runner 输出提交到 Task 5 PR。

当前验证：Task 4 聚焦测试 6 项通过；`./scripts/verify-local-ai.sh` 为 77 项通过，RTMDet-m/RTMPose-m CPU 探针通过；真实视频预检检测耗时约 4 分钟，使用每 6 帧采样，候选数 6，代表图完整率 6/6。

#### Task：Stage 6 Task 5 FastAPI 两阶段分析编排（真实候选联调已通过）

- [x] `local-ai` 环境接入本地工作区、上传完成回调、候选/目标/结果四个接口和受保护结果内容路径。
- [x] 本地 runner 使用独立 `.local-ai/venv/bin/python` subprocess；worker 异常进入 `failedRecoverable`，不把上传请求误报为 500。
- [x] API 与状态机测试、OpenAPI 合约和标准后端回归通过。
- [x] 使用真实 `.local-ai` 环境和 `82MAJOR Trophy` 视频返回 3 个以上候选和三张代表图。
- [x] 实现 `resume_pending()` 的检测/目标队列恢复、持久 Job 状态和目标选择幂等键。
- [x] 真实 FastAPI smoke 完成上传、候选查询、重启后候选恢复和目标选择提交；耗时 280.18 秒。
- [x] 目标姿态、动作分段和结果包由 Task 7 实现，不在 Task 5 验收范围内；Task 7 已完成本地实现，待用户验收。

当前验证：`./scripts/verify-backend.sh` 为 203 项通过、1 项真实视频 smoke 默认跳过；Worker 测试和 `./scripts/verify-local-ai.sh` 均为 77 项通过；真实 API smoke 为 1 项通过。

#### Task：Stage 6 Task 6 iOS 真实分析接入（代码已实现，待 Xcode 运行验收）

- [x] Swift DTO 与 HTTP 请求覆盖候选、目标选择、结果元数据、Bearer/配对令牌和相对路径安全。
- [x] 真实轮询状态覆盖检测、候选等待、目标分析、结果就绪和可恢复失败。
- [x] 真实分析页不再提供手动跳过；候选舞者页在真实任务下显示服务端候选和代表图，Fake/Preview 仍保留静态演示路径。
- [x] SwiftData 增加可选的目标候选 ID、结果 SHA-256 和结果字节数，不保存候选图字节。
- [ ] 在 CoreSimulator 服务恢复后运行 `./scripts/verify-ios.sh`，并联调本地 FastAPI Task 5 端点。
- [x] Task 6 实现已由 GitHub PR #15 合并到 `main`；Xcode 26.6 Simulator 无测试构建通过。
- [ ] Xcode 26.6 `xcodebuild test` 会触发 CoreSimulator 服务断开；PR #16 为兼容性修复，等待用户合并。

#### Task：Stage 6 Task 7 目标姿态、动作分段与 Analysis Package（已完成）

- [x] Task 7 范围确认：RTMPose-m 目标姿态、聚光轨迹、基础节拍、可解释难度、重复组和离线结果包。
- [x] 姿态帧、时间轴、基础节拍和结果包不变量测试通过；结果包使用固定成员、成员哈希和原子发布。
- [x] Worker `target` 从占位错误升级为真实 RTMPose-m 目标分析，并按模型清单 SHA-256 门禁加载权重。
- [x] 使用 `82MAJOR Trophy` 选定舞者生成并校验有效 `result-v1.zip`，包含 17 个姿态帧、17 个聚光关键帧和 5 个练习片段。
- [x] 真实 FastAPI smoke 使用包含舞者的 32 秒视频片段，完成上传、候选列表、重启恢复、选择舞者、`resultReady` 和结果 ZIP 下载。
- [x] 本地 AI 回归 86 项通过；后端相关回归 202 项通过；真实 FastAPI smoke 1 项通过（33.37 秒）。
- [ ] 当前真实门禁使用 `--frame-stride 30` 低成本采样；完整 30fps 目标精度、身份确认和 iOS 结果包渲染留到后续验收。
- [x] iOS 练习页导入和渲染留到 Task 8，不在本轮修改。

#### Task：Stage 6 Task 8 iOS Analysis Package 导入与练习页渲染（已完成）

- 范围：下载并校验 `result-v1.zip`，解析姿态轨迹、聚光轨迹、动作时间轴和置信度，接入现有练习页播放器。
- 不包含：云端 GPU、账号登录、音乐语义分段、完整 30fps 精度和动作纠错。
- 验收：真实 FastAPI 结果可在 iOS 本地保存；练习页能显示目标聚光、骨架开关、动作节点、难度和循环练习；下载失败或结果损坏时有可恢复错误状态。
- 测试：Swift 单元测试、iOS 构建、真实本地 API 联调；Simulator 视频解码问题继续记录，不把模拟器画面当作真实 iPhone 验收。
- 2026-07-21 用户确认开始 Task 8；首个实现范围为无压缩 ZIP 结果包解析、SHA-256/字节数校验、本地原子落盘、练习页真实时间轴、聚光框和骨架开关。
- 2026-07-21：结果包解析/API 下载聚焦 Swift 测试通过；`./scripts/verify-ios.sh` 通过（完整测试、UI 启动、Staging、Release）；后端 `203 passed, 1 skipped`；32 秒真实视频 FastAPI smoke 通过（`1 passed in 32.37s`）。实现提交 `d41ae05`，Draft PR #22 已推送，等待用户审核合并。
- 2026-07-21：真实短片首次目标分析发现 RTMPose 边界点越界，已在姿态适配器增加有限值检查和 `[0,1]` 裁剪，并通过回归测试；不是结果包格式错误。
- 2026-07-21：用户确认 PR #22 已合并；合并提交 `8d637d1af70615c3705765100aadc48bdce809a4`，Task 8 正式验收完成。

#### Task：Stage 6 Task 9 单视频端到端验收与可重复 Demo（进行中）

- 范围：加入本地 AI Demo 一键启动脚本、Simulator/真机配对说明、模型许可证/版本记录、验收记录模板，并把三套验证脚本和真实 82MAJOR 视频验收串成可重复流程。
- 不包含：三视频泛化、云端 GPU 迁移、登录、音乐语义分段、动作纠错、付费和新的 AI 模型。
- 数据流：本机视频 -> 本地 FastAPI -> 独立 Worker -> Analysis Package -> iOS 本地保存与练习页；测试视频、候选图、截图和绝对路径不进入 Git。
- 成本与安全：仅使用本机 CPU/现有模型，不创建云资源；本地服务仅回环或短期私有 LAN 配对，令牌不写入仓库，进程结束即失效。
- 验收：`verify-local-ai.sh`、`verify-backend.sh`、`verify-ios.sh` 全部通过；真实视频完成候选、选人、目标分析、导入、聚光、骨架、低置信度、时间轴、难度/重复、速度、镜像、循环和离线重启检查；记录实际耗时、包大小、限制和未执行项目。
- 当前状态：Task 9 实现和自动门禁已完成，状态为“待验收”；真实视频短片链路通过，等待用户在 Xcode/真机完成视觉和离线产品检查。
- 实际证据：本地 AI `89 passed`，后端 `207 passed, 1 skipped`，iOS 测试及 Staging/Release 构建通过；真实 smoke `1 passed in 31.35s`。完整记录见 `docs/ai/ACCEPTANCE_2026-07-21.md`。
- 2026-07-21 次要联调修补：真实 App 上传、候选和目标分析均成功，但候选图/结果包曾被错误拼接到 API 根路径而返回 `404`；已改为带 Job 作用域和认证头的内容路由，真实 smoke 增加候选图下载验证并通过 `1 passed in 32.61s`。该修补另行提交 PR，未修改用户已有 Xcode 工程改动。
- 2026-07-21 逻辑复查修补：目标舞者一旦选定后禁止切换到另一候选，分析内容路径限制在 Job 的 `analysis/` 目录，iOS 候选页在可恢复失败时显示错误与重试按钮；后端回归 `209 passed, 1 skipped`，iOS Debug Simulator 构建和新增状态测试通过。该修补未修改用户已有 Xcode 工程改动。
- 2026-07-23 代码复查修补：发现 API 返回的稳定内容路径带有 `analysis/` 前缀，但服务端又将它附加到 `analysis/` 目录，导致候选图与结果包被错误解析为 `analysis/analysis/...` 并返回 404。现已把公开内容路径明确为 `analysis/<file>`，服务端仅在验证此前缀后定位到 Job 私有分析目录；新增合法结果包路径与越界路径回归测试。后端完整门禁为 `210 passed, 1 skipped`。
- 2026-07-23：用户确认开始竖屏全身跟随练习页实现。范围仅为 iPhone 17 Pro Max（iOS 26.5）的 iOS 播放渲染：消费既有全身姿态和聚光轨迹，生成 9:16 全身优先裁切，轨迹不可靠时回退完整画面。不会修改模型、Analysis Package schema、后端 API、云资源或 iOS 27 适配。规格为 `docs/superpowers/specs/2026-07-23-portrait-follow-camera-design.md`，实施计划为 `docs/superpowers/plans/2026-07-23-portrait-follow-camera.md`。
- 2026-07-23：竖屏跟随 Task 1 已完成并通过独立代码审查。iOS 26.5 聚焦测试验证 9:16 裁切、全身关键点保留、低置信度/无效/越界/负尺寸轨迹回退，以及异常关键帧不可跨越插值。提交范围仅为纯 Swift 几何与测试；Task 2 开始实现 AVFoundation 真实视频合成。
- 2026-07-24：竖屏跟随 Task 2 已完成并通过独立代码审查，状态为“待验收”。`AVMutableVideoComposition` 现在产生精确 9:16 像素输出；连续有效轨迹使用裁切/变换 ramp，旋转素材保持正向，轨迹不可用时完整画面以黑边适配。先前文件级 Swift Testing 筛选会静默执行 0 项，现改以完整 `kpopTests` 目标验证：iPhone 17 Pro Max（iOS 26.5）共 91 项通过、0 失败，Debug 构建通过。Task 3 尚未开始，待用户验收 Task 2。
- 2026-07-24：用户确认任务继续，竖屏跟随 Task 3 开始。范围为把已验证的 9:16 合成播放器接入练习页，映射聚光框和全身骨架至有效裁切区域，并展示“全身跟随 / 完整画面 / 跟随数据不可用”状态；不修改后端、模型、结果包 schema、云资源或 iOS 27 适配。
- 2026-07-24：竖屏跟随 Task 3 的代码与自动门禁完成，状态为“待验收”。练习页现在按视频/结果包变化异步重建 `AVPlayerItem`，使用 9:16 `AVPlayerLayer` 播放已验证的跟随合成；聚光框和姿态点使用同一活动裁切投影，完整画面回退时映射到居中的 aspect-fit 有效视频区域，镜像继续同时作用于视频与 overlay。界面显示“全身跟随 / 完整画面 / 跟随数据不可用”三态，并保留速度、循环、进度观察和离开页面清理。2026-07-24 在 iPhone 17 Pro Max、iOS 26.5 Simulator（UDID `DF1DB4C3-C579-46A7-8BEB-D1B01D99A7DA`）运行完整 Xcode 测试：xcresult 总计 `96` 项通过、`0` 失败（动态参数展开为 `99` 次通过）；Debug 构建成功。后端回归为 `210 passed, 1 skipped`，Terraform 格式门禁通过。未修改后端、模型、Analysis Package schema、云资源或 iOS 27 适配。真实 82MAJOR 视频、镜像/速度/循环/离线重启的视觉检查尚未执行：仓库按隐私规则不保存样本，且既有验收标准要求真实 iPhone，不以 Simulator 画面替代；需用户提供本地样本并在真机完成最终验收。
- 2026-07-24：用户验收竖屏跟随 Task 3，并确认本地合并。Task 3 状态更新为“已完成”；实现提交 `fe29357` 已快进合并到本地 `main`。合并后在干净 worktree 运行完整 iOS 测试时，发现与 Task 3 无关的既有 `AnalysisAPIClientTests/candidateImagePathCannotEscapeConfiguredOrigin` 失败：已提交客户端尚未拒绝绝对 URL 内容路径，但当前主工作区存在未提交的匹配 API 修复。该用户在制品未被纳入本次合并，需在其所属 Task 单独验证和提交。
- 2026-07-24：用户授权将内容路径安全修复独立合入 `main`。`AnalysisAPIClient.contentURL` 现在拒绝带 scheme、host、query 或 fragment 的相对内容路径，防止外部 URL 或参数进入受保护内容路由；既有路径逃逸回归测试在完整 iOS 测试目标中通过。验证结果为 iPhone 17 Pro Max、iOS 26.5 Simulator 完整测试 `95` 项通过、`0` 失败（动态参数展开为 `98` 次通过），Debug 构建成功。
- 2026-07-24：用户指定以 iPhone 17 Pro Max（iOS 26.5，UDID `DF1DB4C3-C579-46A7-8BEB-D1B01D99A7DA`）Simulator 进行人工验收。基于干净 `main`（`3944ffd`）的完整 `xcodebuild test` 退出码为 `0`，输出无测试失败；Debug App 成功构建、安装和启动。首次立即截图发生在首帧绘制前而显示白屏；重启后等待 8 秒，首页正常展示 SwiftData 中已有项目、练习项目统计与导航入口。指定的 `-resultBundlePath` 未生成可由 `xcresulttool` 读取的 `Info.plist`，因此本轮不重复宣称精确测试计数。此结果仅为 Simulator 启动与首页视觉冒烟，不替代真实视频的导入、竖屏跟随、镜像/速度/循环或离线重启验收；Task 9 保持待验收。
- 2026-07-24：用户确认练习页重设计采用 B2“全身锁定舞台”：视频占首屏约 84%，移除黄色目标框，所选舞者以完整全身安全区域稳定构图，骨架默认关闭且仅作低干扰叠加，播放/镜像/循环/骨架/速度收进 45pt 视频底缘控制栏。设计规格为 `docs/superpowers/specs/2026-07-24-practice-full-body-stage-design.md`；尚未开始产品代码实施。
- 2026-07-24：用户审阅并通过 B2 设计规格，随后授权开始实施。实施计划为 `docs/superpowers/plans/2026-07-24-practice-full-body-stage.md`；将按稳定全身构图、骨架拓扑、沉浸舞台和 Simulator 验收四个独立任务测试先行推进。

## 最近完成任务

### Task：Stage 6 Task 3 确定性媒体预检与分析代理（已验收）

**目标：** 为后续人物检测建立可重复、隐私安全的媒体输入门禁，输出固定时间基准且最高 720p/30fps 的 H.264/yuv420p 分析代理，原始素材保持不变。

**Subtask 1：合法合成媒体与失败契约**

- [x] 用 FFmpeg 生成短时测试图案，覆盖高分辨率高帧率、低分辨率低帧率、旋转、无音频、仅音频、损坏字节和超时长元数据。
- [x] 先写稳定错误码、报告字段和代理规格失败测试，不读取用户舞蹈视频。

**Subtask 2：严格媒体预检**

- [x] 使用 argv 调用 FFprobe 并严格解析 JSON、分数帧率和旋转元数据，不经过 shell 插值。
- [x] 拒绝损坏、无视频轨、超过 6 分钟、超过 2 GiB 和非 H.264/HEVC，用户可见错误不包含文件名或绝对路径。

**Subtask 3：只降不升的原子代理**

- [x] 高于规格时降至最高 720p/30fps；540p24 等低规格输入保持尺寸和帧率，不升格。
- [x] 输出 H.264/yuv420p、从零开始的稳定时间基准；失败不留下半成品，成功后重新 FFprobe 验证。

**完成条件：** 媒体聚焦测试、完整 Worker 测试、`verify-local-ai.sh`、后端回归、静态检查和独立代码审查全部通过；更新文档后提交 GitHub。**成本：** 仅本机 CPU/磁盘，云端费用 `0`。**安全风险：** 恶意媒体、路径泄露、shell 注入和半成品代理必须由无 shell argv、稳定错误、超时与原子发布测试阻断。**回退：** 不迁移数据、不修改源视频、不调用云 API；删除生成代理并撤销本分支即可恢复。

实际结果：Task 3 已实现 MP4/MOV/M4V、H.264/HEVC、6 分钟和 2 GiB 门禁，严格解析 VFR 双帧率、旋转、默认视频/音频轨与起止时间。代理只降不升，输出 H.264/yuv420p，并在发布前复核尺寸、帧率、视频和音频完整性。并发发布使用 job 专属目标文件锁和 first-writer-wins；同一目标必须绑定不可变 job/source，后续调用仍预检源文件并返回已验证代理。实现未读取用户视频、未运行人物分析、未修改 iOS/API、未创建云资源。

与原计划差异：为已有 2 GiB 上限新增稳定错误码 `file_size_exceeded`，已同步到实施计划和 README；这是更明确的客户端可处理错误，不改变输入上限。

### Task：Stage 6 Task 2 持久化分析合约与工作区（已验收）

**目标：** 为后续真实媒体预检与人物分析建立可恢复、可隔离、模型无关的数据边界；API 只暴露相对内容路径，不暴露本机绝对路径。

**Subtask 1：稳定 DTO 与状态合约**

- [x] 先写全部状态、候选舞者、目标选择、结果元数据和错误详情的失败测试。
- [x] 实现 Pydantic DTO 与跨端 JSON fixtures，保持 schema version `1`。

**Subtask 2：持久化分析仓库**

- [x] 先写重启恢复、原子替换、owner 隔离、同一 not-found 和路径穿越失败测试。
- [x] 实现 `<OBJECT_STORAGE_ROOT>/<owner>/<job>/analysis/` 下的 JSON 持久化。

**Subtask 3：工作区与 Job 状态转换**

- [x] 先写 hard-link、copy fallback、源文件不变和 compare-and-set 失败测试。
- [x] 实现上传提升与 InMemory/Firestore JobRepository 条件更新。

**完成条件：** 聚焦测试、完整 `verify-backend.sh`、静态差异检查和独立代码审查全部通过；更新文档后提交 GitHub。**成本：** 仅本机 CPU/磁盘，云端费用 `0`。**安全风险：** owner/path 校验错误可能造成越权或路径穿越，必须以相同 not-found 与根目录 containment 测试阻断。**回退：** 本任务不迁移现有数据、不调用云 API，撤销本分支即可恢复。

实际结果：稳定分析 DTO、schema version `1` fixtures、文件型 AnalysisRepository、本地隔离工作区及 InMemory/Firestore Job compare-and-set 已实现。上传提升接口只接收 `owner_id/job_id/upload_id`，源路径由受控根目录推导；发布和 JSON 替换使用唯一临时文件、非覆盖 hard-link 或原子 replace，并对文件及父目录执行持久化同步。Task 2 未增加 API route、未读取真实视频内容、未运行模型、未修改 iOS，也未创建或调用云资源。

### Task：Stage 6 Task 1 本地 AI 运行环境门禁（已验收）

**目标：** 在不污染 Cloud Run API 依赖的前提下，验证 FFmpeg、RTMDet-m 和 RTMPose-m 至少能通过 MPS 或 CPU 完成真实单帧推理。

- [x] 验证现有 backend 与 iOS 基线。
- [x] 先写运行时与模型清单失败测试。
- [x] 建立隔离 Python 3.11 环境与 FFmpeg 前置检查。
- [x] 核对代码、权重来源、SHA-256 与许可证文件。
- [x] 运行真实单帧推理门禁并记录设备、耗时和版本。
- [x] 完整回归和文档更新。
- [x] 提交并推送 GitHub 分支。
- [x] GitHub PR #8 已创建并合并。

实际结果：Python 3.11.15、FFmpeg/FFprobe 8.1.2、PyTorch 2.13.0、MMCV 2.1.0、MMDetection 3.3.0 和 MMPose 1.3.2 已在 macOS 27 arm64 隔离环境安装。RTMDet-m 与 RTMPose-m 对合成单帧真实推理均通过；MPS 未通过整组探针，按设计仅回退一次 CPU。首次冷探针 28.553 秒；两份 checkpoint 均在每次模型加载前重新校验 SHA-256。提交前审查发现的许可证拒绝规则、精确安装约束、空检测结果和过期能力报告问题均已增加回归保护。

### Task：Stage 6 本地真实 AI 闭环产品设计（已验收）

**目标：** 固定首个真实 AI 成品范围与实施边界，避免账号和云部署继续阻塞 AI 验证。

- [x] 确认不在测试版加入面向用户的账号登录。
- [x] 确认先在 Mac 本地运行真实 AI Worker，再迁移 Google Cloud。
- [x] 确认两阶段流程：真实候选舞者后再分析一名目标舞者。
- [x] 确认成品播放器为聚光跟随、可开关骨架和动作时间轴。
- [x] 确认首版只做 BPM、节拍和强拍，不做音乐语义段落。
- [x] 确认首条 `82MAJOR Trophy` 视频的验收指标与回退方案。
- [x] 用户验收仓库内书面设计规格，GitHub 合并提交 `ff2350d`。
- [x] 编写实施计划 `docs/superpowers/plans/2026-07-16-stage-6-local-real-ai-vertical-slice.md`。
- [x] 用户验收实施计划。
- [x] 开始测试先行实施。

### Task：完成 Stage 5B 部署后收敛与验证（已验收）

**目标：** 消除 Terraform 假漂移并完成真实身份隔离验证。

**Subtask 1：Cloud Run scaling 漂移修复**

- [x] 复现部署后 `terraform plan`：`0 add / 1 change / 0 destroy`。
- [x] 确认根因是 Google API 自动回填服务级 `scaling=0`，实际模板级 `min=0/max=1` 未改变。
- [x] 添加失败契约测试，要求 Terraform 忽略该 Provider 默认字段。
- [x] 实现最小 Terraform 修复并使测试通过。
- [x] 针对真实云 state 执行只读 `terraform plan`，结果为 `No changes`、退出码 0；无需 apply。
- [x] 修复提交 `57a7554` 已由 PR #2 合并。
- [x] 用户合并后，从主分支再次确认 `terraform plan -detailed-exitcode` 返回 0。

**Subtask 2：真实双身份冒烟测试**

- [x] 确认低成本测试方案与不可删除配置风险。
- [x] 在 Terraform 中加入 Firebase Authentication 初始化配置，并显式关闭 Email、Phone、Anonymous 登录。
- [x] 审查并应用只新增 Identity Platform 配置的 Terraform plan：`1 added / 0 changed / 0 destroyed`。
- [x] 显式设置 Terraform quota project，并锁定 `multi_tenant.allow_tenants=false`；部署后 plan 为 `No changes`。
- [x] Auth 初始化配置提交 `420493d` 已由 PR #3 合并。
- [x] 创建两个临时 Custom Auth 测试身份。
- [x] 使用两个不同 Firebase ID Token 运行 `cloud-bootstrap.sh smoke`。
- [x] 删除临时测试用户并确认没有残留测试任务或签名权限。
- [x] 验证用户 A 创建记录、用户 B 获得同一 `404`、用户 A 删除后再次 GET 为 `404`。

## 数据流、API 与存储位置

1. iPhone 在本地校验并生成最高 1080p 的上传副本，原视频仍保存在 App 本地。
2. App 使用 Firebase ID Token 调用 Cloud Run `/v1/uploads` 和 `/v1/jobs`。
3. Cloud Run 将上传与任务元数据写入 Firestore，不转发视频字节。
4. App 通过私有 GCS resumable session 直接上传到 Source Bucket。
5. Source Bucket 对象 1 天后清理；Result Bucket 对象 7 天后清理；Firestore `uploads.ttlExpiresAt` TTL 已为 `ACTIVE`。
6. 后续 AI Worker 将读取 Source Bucket，写入 Result Bucket；App 下载 Analysis Package 后保存到本机。
7. Stage 6 本地 Worker 已通过显式 smoke 读取用户提供的 `82MAJOR` 视频；视频、代理、候选图和结果仅写入 Git 忽略的临时本地工作区，模型、虚拟环境、锁文件和能力报告位于 `.local-ai/`。
8. Task 2 将分析状态和结果 JSON 原子保存在 `<OBJECT_STORAGE_ROOT>/<owner>/<job>/analysis/`；调用者只能使用受校验的 owner、job 和相对内容路径，重启后可从磁盘恢复。
9. 本地上传提升从 `<OBJECT_STORAGE_ROOT>/<owner>/uploads/<upload>/source.mp4` 创建到任务工作区的不可覆盖副本；Job 状态通过 compare-and-set 更新，状态不匹配时不写入。
10. Task 3 对 job 工作区源视频执行 FFprobe 门禁，再在同目录临时文件中生成最高 720p/30fps 代理；完整性复核、文件同步和原子替换成功后才暴露 `proxy.mp4`，失败保留既有有效代理。

## 技术栈与架构摘要

- iPhone：SwiftUI、SwiftData、AVFoundation、Swift Concurrency。
- API：Python 3.13、FastAPI、Pydantic、Firebase Admin SDK。
- 云端：Cloud Run、Firestore、Cloud Storage、Artifact Registry、Terraform。
- 当前容器：`sha256:3a933b0562e8aaa10b0981e12f35a90f3449b5282a60ea0019ce2b1fe3d68f58`。
- 本地 AI 基线：Python 3.11.15、FFmpeg 8.1.2、PyTorch 2.13.0、MMCV 2.1.0、MMDetection 3.3.0、MMPose 1.3.2；媒体预检、720p/30fps 分析代理、RTMDet-m/ByteTrack 候选、RTMPose-m 目标姿态、基础节拍和结果包均已有本地实现。

## 测试与验证记录

### 2026-07-16 本地与部署前

- `./scripts/verify-backend.sh`：146 项通过，0 失败。
- `./scripts/verify-ios.sh`：iOS 单元测试、UI 冷启动、Staging 和 Release Simulator 构建通过。
- `terraform validate` 与 `terraform fmt -check -recursive`：通过。
- 独立部署门禁复审：P0/P1/P2 均为 0。

### 2026-07-16 Stage 6 Task 1

- `.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_runtime_probe.py -q`：26 项通过，0 失败；包含未批准模型/依赖许可证、artifact/模型篡改、空/非有限检测框、精确约束和过期能力报告保护。
- `./scripts/bootstrap-local-ai.sh`：通过；57 个 macOS arm64 artifact 先按 `requirements-macos-arm64.lock` 强制 SHA-256 下载，再从本地目录离线安装。artifact lock SHA-256 为 `9dda16ab9a97d4b366a2557a8a02d920edcccf744d06d8b6f5d0b54eb29e4d05`；许可证清单 SHA-256 为 `b21d11d3995cdcf47c4d3c620008c6aa005b2ff763b35d84a11122f18ba935c5`。
- `./scripts/verify-local-ai.sh`：通过；FFmpeg/FFprobe 8.1.2，RTMDet-m/RTMPose-m `detector_ready=true`、`pose_ready=true`、`device=cpu`，最终复核耗时 5.956 秒。
- `./scripts/verify-backend.sh`：146 项通过，0 失败，1 个既有 Starlette/httpx 弃用警告；Cloud API 环境未安装 torch、MMCV、MMDetection 或 MMPose。
- iOS 基线：单元测试、UI 冷启动、Staging 和 Release Simulator 构建通过；本 Task 未修改 iOS 产品代码。
- 许可证：manifest 在安装前仅接受本阶段已审查的 Apache-2.0 模型；依赖 metadata/随包许可证已完成技术 Demo 审查。`xtcocotools` wheel 内 MIT/BSD 许可证 SHA-256 为 `f96addc34b360737be24174358254ae2c36ab9f757d7810cb52ef5114a25f1cc`；商品发布仍须专项法律复核与 notices 汇总。

### 2026-07-17 Stage 6 Task 2

- 聚焦持久化、工作区、合约与 Firestore CAS 测试：`58` 项通过，`0` 失败。
- `./scripts/verify-backend.sh`：`197` 项通过，`0` 失败，`1` 个既有 Starlette/httpx 弃用警告。
- `git diff --check ee48f5a..HEAD`：通过，无空白错误。
- 初次独立审查发现的任意源路径越权、并发覆盖、固定临时文件冲突、NaN/Inf 和目录持久化风险均已修复并增加回归测试；最终独立复审 `P0/P1/P2` 均为 `0`。
- 本任务未运行 iOS、真实视频、AI 模型或云环境测试，因为改动仅限后端本地持久化边界，未修改相应运行链路。

### 2026-07-17 Stage 6 Task 3

- `.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_media.py -q`：`45` 项通过，`0` 失败；fixtures 全部由 FFmpeg 临时生成，未读取或提交用户视频。
- `./scripts/verify-local-ai.sh`：Worker `71` 项通过，`0` 失败；RTMDet-m/RTMPose-m CPU 探针继续通过，最终探针耗时 `4.876` 秒。
- `./scripts/verify-backend.sh`：`197` 项通过，`0` 失败，`1` 个既有 Starlette/httpx 弃用警告。
- Python `compileall`、fixture/验证脚本 `bash -n` 和 `git diff --check`：通过。
- 三轮独立审查发现的 VFR 绕过、并发报告错配、2 GiB/容器、多流选择、视频/音频完整性、动态超时和幂等源预检问题均已修复；最终代码复审 `P0/P1/P2` 均为 `0`。
- 未执行 iOS、真实舞蹈视频、Linux 或云环境测试，因为本任务未修改这些链路；6 分钟真实 4K/HEVC 转码耗时仍需后续性能样本验证。

### 2026-07-16 真实云环境

- Terraform apply：`12 added / 2 changed / 0 destroyed`。
- Cloud Run：`min=0`、`max=1`、`1 CPU`、`512MiB`、`APP_ENVIRONMENT=cloud`。
- Source Bucket：新加坡、禁止公开、统一访问、软删除 0、1 天 Delete 生命周期。
- Result Bucket：新加坡、禁止公开、统一访问、软删除 0、7 天 Delete 生命周期。
- Firestore TTL：`uploads.ttlExpiresAt` 状态 `ACTIVE`。
- Artifact Registry：7 天清理所有旧版本，同时保留最近 5 个版本；当前约 82.4 MB。
- Cloud Run scaling 假漂移修复验证：`terraform plan -detailed-exitcode` 返回 0，`No changes`，未执行 apply。
- Firebase Authentication：Identity Platform 已初始化；Email、Phone、Anonymous 和 Multi-tenant 均关闭，apply 为 `1 added / 0 changed / 0 destroyed`，部署后 plan 为 `No changes`。
- 双身份 smoke：`health=ok`、无效开发令牌 `401`、`identity_isolation=ok`、Bucket 私有和 Cloud Run 成本门禁通过。
- 清理复核：临时 Firebase 用户 `0`、临时 Firestore 任务 `0`、临时 Token Creator IAM 绑定 `0`。

## 部署环境与成本控制

- 项目：`stage-lab-dev-gary-202607`。
- 区域：`asia-southeast1`。
- 预算：JPY 1,000/月项目专属告警，阈值 10%/50%/80%/100%；预算不是硬上限。
- Cloud Run 空闲缩容到 0，最大 1 个实例；无 GPU、无常驻 Worker。
- Bucket 禁止公开访问，视频和结果分别按 1 天与 7 天清理。
- Artifact Registry 最少保留最近 5 版，超过 7 天的旧版允许清理。

## 已知问题与风险

- **已解决：** Cloud Run 服务级 scaling 假漂移已由 PR #2 合并，并从主分支在真实云 state 上复核为零变更。
- **已解决：** 两个真实 Firebase 临时身份的线上所有权隔离测试通过，测试身份、任务和临时 IAM 授权已清理。
- **不可逆配置，已确认：** Identity Platform 项目配置初始化后不能删除；Terraform 使用 `prevent_destroy`，且本阶段不开放 Email、Phone、Anonymous 登录。
- **产品缺口：** iOS 尚未接入 Sign in with Apple 和生产 Firebase Token，因此当前 App 不能完成正式云端登录上传流程。
- **功能缺口：** 完整 30fps 精度、身份不确定确认、音乐语义段落和云端 GPU 迁移仍未完成；Task 9 的 iOS/真机视觉、低置信度和离线重启检查仍待人工验收。
- **已缓解但未闭环：** 2026-08-04 真实本地样本验证发现追踪器仅保留结束时活跃轨迹，候选与姿态曾只覆盖约 177--180 秒。现已归档结束轨迹并用于候选/目标分析，候选首段扩展至 36.8--92.8 秒、姿态帧从 17 提升至 278；快速位移、长遮挡和换位后的同一人重识别仍未实现，候选碎片会增多，不能宣称全片持续锁定。
- **阶段变更：** 用户登录与正式云上传联调已延期；Stage 6 先解决真实 AI 成品闭环。
- **已缓解：** RTMDet-m/RTMPose-m 已在 Apple Silicon 完成 CPU 单帧真实推理；MPS 未通过整组门禁，当前稳定设备固定为 CPU，后续性能验收不能假设 GPU 加速。
- **已缓解：** Task 2 的 owner/path 隔离、路径穿越、并发发布、原子写入、重启恢复、非有限浮点数和 Job CAS 已有自动化回归保护；当前仅完成本地文件实现，尚未通过 API 暴露。
- **已缓解：** Task 3 已对 shell 注入、路径泄露、VFR 上限绕过、超大文件、错误容器、多流、截断音视频和并发发布增加自动化保护；当前只在 macOS 27/FFmpeg 8.1.2 验证，Linux 与真实 6 分钟性能尚未验证。
- **商品化法律风险：** OpenMMLab 代码与 checkpoint artifact 许可证门禁通过，但当前官方检测/姿态权重的训练数据包含 COCO、Objects365 和 Body7 来源。发布商业版本前必须完成训练数据与模型权重的专项法律复核；本地技术 Demo 通过不等于 App Store 法律批准。
- Terraform state 当前只保存在主检出目录本机；丢失会增加基础设施恢复难度，需要后续迁移到受保护的远端 state。

## 下一阶段建议

Stage 6 Task 9 自动实现和门禁已完成；下一步是用户在 Xcode/真机完成剩余人工验收，确认后再关闭 Task 9。

## 阶段验收记录

- 2026-07-16：用户回复“已合并并验收 Stage 5B”，Stage 5B 正式标记为“已完成”。
- 2026-07-16：用户逐项确认 Stage 6 产品设计；仓库书面规格仍待用户验收。
- 2026-07-16：用户回复“已合并并确认规格”，Stage 6 书面规格正式验收，进入实施计划编写。
- 2026-07-16：用户回复“已合并并确认实施计划”，Stage 6 开始执行 Task 1。
- 2026-07-16：Stage 6 Task 1 完整技术门禁通过，状态更新为“待验收”；尚未开始 Task 2。
- 2026-07-17：用户回复“已合并并验收 Task 1”；GitHub PR #8 合并提交 `750e047` 已核实，Task 1 正式标记为“已完成”，Task 2 尚未开始。
- 2026-07-17：用户确认开始 Task 2；状态更新为“进行中”，尚无 Task 2 产品代码或部署变更。
- 2026-07-17：Task 2 稳定 DTO、原子文件仓库、隔离工作区与 Job CAS 已实现；聚焦 `58` 项和后端全量 `197` 项测试通过，状态更新为“待验收”，尚未开始 Task 3。
- 2026-07-17：用户回复“已合并并验收 Task 2”；GitHub PR #10 合并提交 `ce3facd` 已核实，Task 2 正式标记为“已完成”，Task 3 尚未开始。
- 2026-07-17：GitHub PR #11 合并提交 `72da1c4` 已核实；用户确认开始 Task 3，状态更新为“进行中”，尚无 Task 3 产品代码、用户视频读取或部署变更。
- 2026-07-17：Task 3 媒体预检与原子分析代理已实现；媒体 `45` 项、Worker `71` 项和后端 `197` 项测试通过，最终审查无 P0/P1/P2，状态更新为“待验收”，尚未开始 Task 4。
- 2026-07-17：用户回复“已合并并验收 Task 3”；GitHub PR #12 合并提交 `c631210` 已核实，Task 3 正式标记为“已完成”，Task 4 尚未开始。
- 2026-07-17：GitHub PR #14 合并 Task 4 代码；真实 `82MAJOR Trophy` 门禁通过，得到 6 个候选和 6/6 完整代表图。
- 2026-07-17：GitHub PR #17 合并 Task 5 API 编排后，PR #18 误将其撤销；本恢复分支重新应用提交 `1543425` 与 `f93a372`，待恢复 PR 合并。
- 2026-07-17：恢复 PR #19 已合并到 `main`；Task 5 增加持久 Job 仓库、状态文件同步、重启恢复、目标选择幂等键和真实 API smoke。
- 2026-07-17：真实 `82MAJOR Trophy` API smoke 通过：`1 passed in 280.18s`，验证上传 -> 候选 -> 重启恢复 -> 目标选择；Task 7 目标分析仍未实现。
- 2026-07-17：用户确认开始 Task 7；范围为目标 RTMPose-m、基础节拍、动作时间轴、难度/重复解释和确定性 Analysis Package，不修改 iOS UI。
- 2026-07-17：Task 7 本地实现和门禁完成；本地 AI 测试 86 项、后端回归 202 项、真实 FastAPI smoke 1 项通过。真实 smoke 使用 32 秒舞者片段和 `LOCAL_AI_FRAME_STRIDE=30`，验证上传 -> 候选 -> 重启恢复 -> 选择舞者 -> `resultReady` -> ZIP 下载；完整 30fps 精度仍待后续验收。
- 2026-07-21：用户确认合并 PR #21；Task 7 以合并提交 `6b1a7a4531eafcdc7ec1dd357a29fd896b4c6c77` 标记为已完成，Task 8 尚未开始，等待开始确认。
- 2026-07-21：用户确认开始 Task 8；结果包解析、成员完整性/哈希校验、API 私有内容下载和本地存储接入已实现，聚焦 Swift 测试通过，练习页渲染与真实 API 联调进行中。
- 2026-07-21：用户确认 Task 8 PR #22 已合并，Stage 6 Task 8 标记为“已完成”。
- 2026-07-21：用户提出开始 Task 9；根据既有实施计划，Task 9 范围为单视频端到端验收、可重复本地 Demo、隐私/资源检查和长期文档，不扩展新 AI 功能，等待范围确认。
- 2026-07-21：用户确认开始 Task 9；状态更新为“进行中”，范围保持单视频验收、可重复本地 Demo、隐私/资源检查和长期文档。
- 2026-07-21：Task 9 实现完成；修复 MPS `nms_impl` 探测错误的 CPU 回退识别，三套自动门禁通过（本地 AI `89 passed`、后端 `207 passed, 1 skipped`、iOS 测试/构建通过），真实短片 smoke `1 passed in 31.35s`。状态更新为“待验收”，等待用户完成人工视觉与真机检查。
- 2026-08-04：用户验收保守混合 Re-ID Task 1；身份簇 Worker 实现正式标记为“已完成”。Task 2 的确认状态机、持久恢复与 iOS 界面尚未开始，需另行确认。

## 最后更新时间与对应 Git 提交

- 最后更新：2026-08-17（Asia/Tokyo，模拟器真实分析状态串扰已修复，等待重新导入视频进行人工回归）。
- 2026-08-17：新的 Simulator 真实上传在选定舞者后进入 `analysis_runner_failed`。根因是一个只有单采样帧的身份片段被序列化为相同开始/结束时间，确认接口要求正长度区间，Worker 由此抛出 `identity fragment interval is invalid`。现将真实单帧片段标准化为最小 1 ms 确认区间，同时允许相同的目标选择在 `failedRecoverable` 后安全重新排队。使用原失败 Job 的持久化身份计划验证，确认可构建 `54.000–54.001s` 的确认；`verify-local-ai.sh` 为 `110 passed`，`verify-backend.sh` 为 `232 passed, 1 skipped`（既有 Starlette/httpx 弃用警告）。运行中的本地服务尚未加载协调器代码，须重启后再做新的 Simulator 上传；失败 Job 仅在临时本地服务存储中，不作为通过的人工验收证据。
- 2026-08-17：针对 iPhone 17 Pro Max（iOS 26.5）显示“正在检测真实舞者 5%”的卡住状态完成根因修复。真实 Worker 实际已到达 `awaitingTarget`；问题是开发者诊断 Job 覆盖了项目的真实 `remoteJobId`，使界面保留过期轮询状态。诊断请求现只更新诊断模型，不再改变项目分析身份。`AnalysisConnectionModelTests` 在模拟器克隆机上 2/2 通过；本地 AI 健康检查通过；已定向清除并重装 Stage Lab App 沙盒。尚未把新的手动导入流程作为通过证据，需用户重新导入视频验证由 5% 前进到舞者选择。
- 2026-08-17：模拟器在已完成真实目标分析后显示“后端响应无法识别”。FastAPI 实际返回了有效的 `awaitingConfirmation` 身份确认（含私有图片路径与 `54.000–54.001s` 单帧区间）；iOS 的 `IdentityConfirmationDTO` 却额外强制解码一个并未纳入后端契约、且完全未被使用的 `kind` 字段。已移除此字段并将 iOS 契约测试改为真实服务端响应形状；iPhone 17 Pro Max（iOS 26.5）定向测试 6/6 通过。本地 FastAPI 健康，更新版 App 已覆盖安装并以当前服务配置启动；等待用户人工确认身份弹窗。
- 2026-08-17：用户确认采用 Apache-2.0 OpenVINO `person-reidentification-retail-0277` 替代 MIT 授权的 OSNet-AIN。Task 1 已完成：macOS arm64/Python 3.11 的 OpenVINO CPU 运行时、模型 YAML/XML/BIN 的固定来源与 SHA-256、失败推理降级、CPU-only 强制与 Re-ID runtime probe 均已加入；复审通过。自动门禁为 `123 passed`，真实 CPU probe 报告 `reid_ready: true`。当前进入外观融合跟踪与身份簇任务；不包含人脸生物识别。
- 2026-08-17：高精度成员 Fancam Task 2（外观融合关联与身份簇）已完成本地代码复核。跟踪器以 OpenVINO 0277 的 Job 私有全身外观向量在交叉/短遮挡时辅助关联，并对同一帧的共享镜头平移及有限缩放做确定性补偿；身份簇仅接受质量不低于 `0.03` 的向量进入自动合并，低质量或竞争分数仍进入确认/拒绝。原始向量不写入公开候选或结果包，只保留 Job 私有运行期。回归：新增镜头平移和低质量向量用例；聚焦 `26 passed`，`./scripts/verify-local-ai.sh` 为 `130 passed`，CPU probe `reid_ready: true`。真实五人样本精度评估保留在后续验收任务，尚未将该结论误记为真实视频通过。
- 2026-08-17：高精度成员 Fancam Task 3（RTMPose WholeBody 与全身竖屏裁切）已通过独立复核。活跃姿态模型替换为经 Apache-2.0 来源、固定 SHA-256 与 CPU probe 验证的 RTMPose-m COCO-WholeBody；序列化使用精确 133 个 COCO WholeBody 命名关键点，非预期数量拒绝发布。成员 Fancam 裁切以可靠头部与双脚踝形成受边界限制的 9:16 全身画面，在整个有序姿态轨迹上插值；可靠姿态断档只在不超过 1 秒时复用最后裁切，之后回退完整画面。验证：WholeBody 聚焦 Python `5 passed`；`verify-local-ai.sh` 为 `131 passed` 且真实 CPU WholeBody probe 通过；iPhone 17 Pro Max（iOS 26.5）完整 `kpopTests` 退出码 `0`（89.133 秒）。未改变 API、结果包 schema、云端或人脸生物识别边界；真实五人视频仍待 Task 4 私有评估。
- 2026-08-17：高精度成员 Fancam Task 4 私有本地 CPU 验收在候选阶段准确失败：使用文档规定的 `LOCAL_AI_FRAME_STRIDE=30`，真实链路在 `88.99s` 后得到 `8` 个候选，未满足五人来源的 `5` 个持久候选基线。测试在此硬门禁停止；目标选择、身份确认次数、WholeBody 鼻子/双脚踝覆盖和 Fancam 裁切输入覆盖均未运行，不能由本次结果推断。未保留测试视频、结果包、帧、嵌入或 Job 目录。后端、本地 AI 与 iOS 全量门禁依 Task 4 规则未执行（真实验收未通过）。
- 2026-08-18：用户确认“准确优先、接受更长本地分析时间”。候选采样与目标姿态采样已解耦为 `6` / `30`，并完成两轮独立复核：跨进程稀疏轨迹只会以私有外观描述重关联，自动锁定要求评分至少 `0.90` 且领先至少 `0.08`；低置信度改为展示实际稀疏目标轨迹的私有裁切与时间区间，只有用户确认 `same` 才纳入该轨迹。自动验证：聚焦 `32 passed`、`verify-local-ai.sh` `138 passed` 且 CPU 模型探针通过。随后同一私有五人来源真实候选验收耗时 `411.29s`，仍得到 `8` 而非 `5` 个候选，硬门禁正确停止；未运行目标姿态、裁切或后续全量门禁，不能声称真实 Fancam 通过。下一步是仅用临时 Job 工件定位仍发生的轨迹/聚类分裂根因，不降低候选数量断言或硬编码团体人数。
- 2026-08-18：用户选择严格短遮挡 Re-ID 恢复方案后，候选阶段专用的内存 dormant gallery 已实现：仅当全身外观评分至少 `0.90`、领先至少 `0.08` 且离场不超过 `3.0s` 才续接轨迹；目标姿态阶段未启用，其他情况仍新建片段并保留确认机制。两轮复审通过，完整本地 AI 门禁 `142 passed`、CPU 探针通过。真实五人候选复测仍在 `366.54s` 得到 `8` 个候选并按硬门禁停止，未运行下游测试。该修复未改善真实候选数，下一步必须重新采集聚合链路证据，不能继续猜测性修改。
- 保守混合 Re-ID Task 1：用户于 2026-08-04 验收；Draft PR #32 仅包含 Worker 身份簇、候选聚合、内部工件与回归测试。
- 已部署 Git 提交：`21161a288e73ebc40a5716b01db1d1f8210037a7`。
- Cloud Run scaling 收敛修复提交：`57a7554`，PR #2 合并提交 `636ed3d`。
- Firebase Authentication 初始化提交：`420493d`，PR #3 合并提交 `59dec60`。
- Stage 5B 真实云验证记录提交：`033db4e`，PR #4 合并提交 `d890ecf`。
- Stage 6 设计合并提交：`ff2350d`。
- Stage 6 实施计划合并提交：`b0d5794`。
- Stage 6 Task 1 实现提交：`49c3f52`，PR #8 合并提交 `750e047`。
- Stage 6 Task 2 实现提交：`a9be8f9`；安全与原子发布加固提交：`796f42e`、`31facdd`、`6a02bb2`、`fcce6b4`；PR #10 合并提交：`ce3facd`。
- Stage 6 Task 2 验收记录：`1744cbf`，PR #11 合并提交：`72da1c4`。
- Stage 6 Task 3 实现提交：`d0b487f`；安全加固提交：`089cf95`、`8ca0eec`；PR #12 合并提交：`c631210`。
- GitHub `main`：Task 9 验收记录 PR #24、项目删除 PR #25、内容路由修补 PR #26 与目标选择/错误状态修补 PR #27 均已合并；Task 9 的真机视觉和离线人工验收仍待完成。

## 历史：macOS 桌面 Fancam 实验记录（2026-08 至 2026-10，原 `codex/fancam-development-snapshot` 分支）

> 2026-12-09 T0 合流时从快照分支并入，仅作历史，当前状态以上文和 `DEVELOPMENT_BLUEPRINT.md` 为准。

> 本分支桌面状态以下列新增记录为准；后面的 iOS/云端基线记录仅为历史，不代表本次发布或现时验证。

### 桌面取景稳定性（2026-10-16）

- 2026-10-20 发布状态 Committed / Pushed：代码与验证记录提交 `78e2e2a493524f7f520149687abbf65c828bb6b3` 已推送 `origin/codex/desktop-fancam`，远端哈希核对一致（退出 0）。仅桌面实验分支；未创建 PR、合并、部署或上传媒体。下一步等待用户观看 r8 验收，不自动扩大身份恢复范围。
- 用户已批准取景层修改计划：区分缺轨迹与构图超限，自适应边距、人物过宽时局部留边，独立镜头控制与尺度记忆，短段通过后全片验证，再提交推送桌面实验分支。Stage Status = In Progress；不改身份门槛、模型或默认 bridge 预览，不上传媒体、不覆盖旧产物。
- 2026-10-16 初步实施记录：新增测试先 6 failed / 53 passed；尺度过期测试另行 RED 为 1 failed / 60 passed。初步实现后 analysis 451 passed / 0 failed（6.14 秒、退出 0），随后进入独立审查及短段对照；最终验证见下方 2026-10-20 记录。
- 独立审查两项 P2（短缺席后推断缩紧、宽高分别平滑造成侧边黑边）已按新增 RED 2 failed / 61 passed 修复，最终取景 63 passed；工作区 analysis 453 passed（6.90 秒）、独立桌面快照 432 passed（7.03 秒），均退出 0。复核无新阻塞项，额外 700 组横/竖屏及小尺寸边缘检查通过。代码保留“身体包含优先于速度限制”的明确例外，不能宣称所有快速动作都有硬速度上限。
- 82–90 秒固定 r7 原始检测轨迹同输入对照已完成：旧 240 帧中 86 全景，新 13 全景，146 普通竖屏＋29 缩边距＋52 局部留边；联系表已核对 B。此短段未重跑姿态/蒙版，不能与完整 r7 成片直接比较。首跑因截取源实际时长略短于 8 秒被校验拒绝（退出 1），按探测时长重跑退出 0，旧输出未覆盖。私有临时证据 `/private/tmp/fancam-camera-6pPDbu/`。
- 2026-10-20 已确认全链路 r8 完成：退出 0，外层 1737.51 秒；输出前缀 `.local-ai/fancam-previews/B-camera-stable-178.662s-20261016-r8`，配置与 r7 一致，不重复运行。1787 采样中身份观测 656、轨迹推断 215、缺失 916，34 次重提示、1656 非空蒙版均不变。最终几何仅保存于 ignored 本机缓存，不保存特征。
- 同一最终几何对照：5360 帧全景 2763→2533（51.55%→47.26%，少 230 帧/7.67 秒），构图超限回退 230→0；新成片 2577 普通竖屏、198 缩边距、52 局部留边，剩余全景全部为缺轨迹。2325 个共同连续步的中心位移 P95 .0128125→.00668096，中心加速度 P95 .0114426→.00555899，最大对数缩放步长 .168137→.0404068；指标支持平缓改善，不等于主观无抖动。
- 2026-10-20 复验：工作区 analysis 453 passed / 0 failed（7.22 秒、退出 0，仅 pytest 缓存写权限警告）；全片解码退出 0。15 组 r7/r8 同时刻画面和全片每 5 秒抽帧已查看：83/84/86 秒恢复 B 局部取景；67.5/115/160/165/170 秒缺口仍在，前景遮挡及源片截肢无法消除。身份准确率、完整动态观看与头脚效果仍未验收。取景 Task = Locally Verified / Awaiting Acceptance；整体离线 Stage 仍 In Progress。提交仅含取景代码、测试和对应记录，不含其他工作区修改或私有媒体。

- 2026-10-20 提交前隔离快照复验 432 passed / 0 failed（6.30 秒、退出 0），不含其他未提交功能的 21 项测试；ffprobe 确认 540×960、30fps、178.666667 秒、5360 帧（退出 0）。验证命令为 analysis pytest（隔离快照关闭缓存）、ffprobe count_frames 与 ffmpeg 全片 null 解码；未运行无关 iOS/API 检查，未上传视频。

### 桌面轨迹连续性修补（2026-10-11）

- 2026-10-15 发布状态 Committed / Pushed：修复提交 `8356ecca98437f913c3cbfddb20e9c2d73c48cbe` 已推送 `origin/codex/desktop-fancam`，远端提交号核对一致（退出 0）。仅实验分支，不代表视觉验收；下一项是诊断 83/84/86 秒已恢复轨迹为何仍触发取景回退，不直接延长保持或放宽身份门槛。
- 当前 Active Task：在已批准桌面实验范围内恢复缺锚点区间，验证改善后提交并推送 `codex/desktop-fancam`；Stage Status = In Progress。不改 iOS/API/默认产品路径，不新增模型或依赖，不上传私有媒体。
- 已定位两处关联断点：近景大框仍有重叠，却被固定中心距离硬门禁提前排除；83.9/84.0 秒反向关联中，旧端点与相邻帧连续路径竞争，使代价差仅 .02432，低于既有 .06 歧义保护。修补让重叠框进入原联合代价计算，并仅在没有可行相邻帧关联时允许旧端点竞争；不放宽身份质量、尺寸、双向一致、双端同身份锚点或歧义门槛。
- 两个根因分别有 RED（1 failed / 28 passed、1 failed / 30 passed），最终局部 31 passed；完整工作区 analysis 443 passed / 0 failed（5.66 秒），独立桌面提交快照 422 passed / 0 failed（6.96 秒），均退出 0。独立只读审查无具体阻塞项；diff check 退出 0。
- 固定 78–92 秒真实检测与锚点重放退出 0（9.3 秒）：B 推断 5→72，双向关联边 612→653；83–88 秒六个已人工确认控制框全部恢复为正确 B。新路径 82.316–90.907 秒，前后锚点均为 B。证据保留在 ignored `.local-ai/fancam-previews/B-paths-20261011/overlap-comparison.json`；重放脚本为 `.local-ai/replay-b-velocity-20261011.py`（历史文件名，当前比较重叠/相邻连续性）。早先主体速度补偿候选仅得到 5 个 B 推断、584 条边，已完整撤回。
- 2026-10-15 恢复并核验 r7 已完成，无需重跑：退出 0，外层 1629.09 秒/内层 1626.56 秒。全片同输入比较 1787 采样，B 身份观测保持 656，推断 148→215；新增 67 点仅在 82.816–89.406 秒，旧 B 采样丢失 0、换框 0。34 重提示、1656 非空蒙版均不变。输出 5360 帧＝1754 观测＋843 桥接＋2763 全景（51.55%），较 r6 少 115 全景帧（3.83 秒、2.15 个百分点）。前缀 `.local-ai/fancam-previews/B-offline-overlap-178.662s-20261011-r7`，同目录 comparison/observations/log/status 为 ignored 本机证据。
- 2026-10-15 ffprobe 与全片解码均退出 0：540×960、30fps、178.666667 秒、5360 帧。查看全部 67 个新增采样的源帧 B 框联系表与 15 个 r6/r7 同时刻成片帧：新增路径持续对应 B，85/87/88/89 秒恢复近景；83 秒旧近景变全景，84/86 秒仍有回退，67.5/160/165/170 秒旧缺口仍在。后排近景包含遮挡前景，部分源片本已截断身体。局部轨迹恢复和净回退减少已验证，但不能宣称整体取景稳定、身份准确率或头脚验收通过；Stage 仍 In Progress。
- 2026-10-15 提交前复验：工作区 analysis 443 passed / 0 failed（8.10 秒、退出 0；仅 pytest 缓存写权限警告），隔离桌面快照 422 passed / 0 failed（6.53 秒、退出 0）；代码与快照一致，diff check 退出 0。本次只提交两处代码/测试文件及本节和对应已知问题；其他已有修改不纳入。验证命令：`python -m pytest backend/workers/analysis/tests -q`（快照加 `-p no:cacheprovider`），`ffprobe -count_frames`，`ffmpeg -v error -nostdin -i <r7.mp4> -f null -`。本轮状态 Locally Verified，提交后以 Git 记录确认发布；不创建 PR、不合并、不部署。

### 桌面分支发布（2026-10-11）

- 用户已授权验证后以 `codex/desktop-fancam` 独立分支提交并推送。仅桌面实验代码、测试、依赖声明与说明；私有视频、权重、标注和成片不发布，其他 iOS/API/Worker 修改保留未提交。
- 拟提交隔离快照的 analysis 测试 418 passed / 0 failed（7.43 秒，退出 0）；真实源两秒 smoke 退出 0（30.5 秒），20 身份观测、60 输出帧完整解码退出 0。确认加载快照模块而不是原工作区。完整工作区回归 439 passed / 0 failed（7.39 秒，退出 0）；多出的 21 项属于未纳入此次桌面提交的其他测试改动。
- 独立审查指出的三个私有标注临时文件已补 ignore，复核通过；diff check 退出 0。全片 r6 运行、解码与画面对照完成，但整体覆盖退化，详见下节；Stage 仍 In Progress。
- 当前代码状态 Committed / Pushed：代码提交 `1798da59f65904ca885594696e949b9001af5be7` 已推送 `origin/codex/desktop-fancam`，远端查询提交号一致（2026-10-11，退出 0）。仅独立实验分支；未创建 PR、合并 main 或部署，Stage 仍 In Progress，不代表已验收或可安装的桌面发行版。

### 离线固定成员轨迹（2026-10-05）

- 2026-10-11 r6 全长验证与对照已完成：运行退出 0，外层 1721.39 秒/内层 1717.99 秒；1787 采样＝656 身份观测＋148 推断＋983 缺失，34 重提示、1656 非空蒙版。输出 540×960、30fps、178.666667 秒、5360 帧，全片解码退出 0；1754 观测＋728 桥接＋2878 全景（53.69%）。相对 r5，推断少 13、全景多 28（约 .52 个百分点），并未改善整体覆盖。
- r5/r6 同时间五秒联系表与 r6 的 82/85/88/115/120/125/130/160/165/170 秒关键帧已核对：85/88/160/165/170 秒仍全景，67.5 秒旧近景变为全景。抽样不构成身份准确率；近景仍可能包含遮挡前景。局部背景位移纠错不等于成片升级，Stage = In Progress，不能标记效果验收完成。既有输出保留；本次只发布独立桌面实验分支，不替换已验收版本。

- 2026-10-11 用户授权有改善则直接改代码。已实施局部镜头补偿验证：继续用现有相位相关估计平移，排除前后帧全部检测框与插值边界，在共同背景像素上比较补偿前后误差；只有位移降低背景误差才采用，否则保留零位移，背景不足仍未知。仅影响离线实验；不改身份、质量或双端锚点门槛，无新依赖。preview 已传递相邻帧检测框。TDD 首轮 1 failed / 23 passed，最终 analysis 439 passed / 0 failed（5.62 秒，退出 0）；diff check 退出 0。
- 78–92 秒固定检测框、固定身份锚点的真实源重放退出 0，重新提取特征的可用性与旧诊断逐框一致。86.603 秒旧横移 .17457 被背景验证拒绝，采用零位移；85–88 秒四个已确认 B 控制点原分属 84.301–86.503 与 86.603–88.905 两段，现在均属于 84.301–88.905 连续路径。局部路径断点改善已证实，但 B 推断采样仍 5，六个控制点仍未获得身份恢复；总双向关联边 623→612，其他路径可能受影响，未证明整体提升。此前背景角点光流候选产生 562/577 条关联边、B 同为 5，已撤下，未作为最终代码。
- 状态 = Implemented / Locally Verified（局部补偿与路径对照）；上述局部验证时未重渲染全片，后续 r6 结果见本节顶部。Stage = In Progress，身份恢复仍未达标。持久化 ignored 证据：`.local-ai/fancam-previews/B-paths-20261011/camera-comparison.json`、`replay-observations.json`；可复现脚本 `.local-ai/replay-b-camera-20261011.py`（本机 CPU、现有源与模型，输出独立临时报告）。下一目标仍是缺锚点路径的安全身份恢复；不能仅靠更长保持或降低门槛。

- 2026-10-11 下一步诊断已完成：复用 r5 检测/身份/离线参数，从开场分析到 92.1 秒，不跑姿态、蒙版或渲染，退出 0，1354.42 秒。921 采样＝388 身份观测＋111 推断＋422 缺失；前向 4511、反向 4458、交集 4110 条边，保存 78–92 秒 140 行路径诊断。六个 83–88 秒既有人工确认 B 框与新检测 IoU 均为 1，置信度 .5619–.8569；原图联系表核对主体为 B。这六帧并非检测漏人，全部在 Re-ID 前因质量 .00536–.02717 低于 .03 被拒绝，无可用特征。
- 路径证据：83 秒所在路径为 82.316–83.900 秒，只有 82.416–82.716 秒 B 前锚点；84 秒候选为孤立节点；85/86 秒路径为 84.301–86.503 秒、87/88 秒路径为 86.603–88.905 秒，后两段均无身份锚点。因此双端同身份条件无法恢复。83.900→84.001 秒补偿后距离 .06994 > .0602 门槛，尺寸比符合条件；86.503→86.603 秒图像估计横移 .17457，B 框未补偿中心距离仅 .03665，前向因边缘夹紧为 .05937（通过 .06），反向 .17617（拒绝），使双向交集断裂。原图对照支持横移估计失真；这是具体局部证据，不能推断所有全景缺口同因。
- 诊断产物保留于 ignored `.local-ai/fancam-previews/B-paths-20261011/`（summary、reviewed-paths、break-checks），脚本 `.local-ai/diagnose-offline-b-paths-20261011.py`；完整临时图与 140 行图记录在 `/private/tmp/B-paths-20261011-r2/`。首轮诊断因缺少多进程入口保护停止（退出 130），入口修正后重跑退出 0，失败未计为产品修复。产品代码与阈值本次未改，Stage 继续 In Progress。下一项优先验证镜头估计的背景支持与双向一致性，之后再评估跨断点的轨迹锚定；不以降低质量门槛或取消双端身份保护替代证据。

- 2026-10-11 续查：四项加强实验已落盘并完成自动验证，但效果未验收，Stage Status = In Progress。弱检测在离线入口以 .1 检出，仅强检测进入身份跟踪；图像相位相关补偿相邻帧平移；遮挡状态为启发式分类；尺度记忆仅由可靠观测更新。没有新模型、提交、上传或产品部署。434 analysis tests passed（6.48 秒，退出 0），diff check 退出 0；该自动验证来自本轮实现时的记录。
- 最新全长 `B-offline-enhanced-178.662s-20261007-r5` 已结束：退出 0，外层 1694.01 秒，内层 1691 秒。1787 采样＝656 身份观测＋161 轨迹推断＋970 缺失；34 重提示、1656 非空蒙版。5360 输出帧＝1754 观测＋756 桥接＋2850 全景（53.17%）；较 20261006 基线少 77 全景帧，改善有限。2026-10-11 全片解码退出 0，82/85/88/115/120/125/130/160/165/170 秒联系表已查看：82/130 秒近景，85/88/160/165/170 秒仍全景。不能声明稳定锁定、身份准确率或全身验收通过。
- 实验失败也保留：首轮缺 timm 依赖路径；r3 全长在镜头变换框归一化时失败；修复后 r4 用舞者队形估计镜头，造成全景 3086/5360（57.57%）退化，已改为图像平移估计。最新 r5 虽恢复并略改善，仍未达效果要求。停止参数试错，下一步需逐段定位可见 B 的路径断裂及锚点不足；尚无下一 Stage。

- 2026-10-06 用户批准加强弱检测利用、镜头运动处理、遮挡状态、尺度记忆，范围仅本机实验，无新模型、人脸或云端。四项任务 In Progress。首项 synthetic RED 为 1 failed / 13 passed：连续弱检测被关联器 .35 门槛切断。实验修补允许 >=.1 弱检测延续强检测启动的匿名路径，弱检测不启动路径并增加关联代价；身份仍需原双端锚点与全局排他约束，不改模板学习或默认产品路径。该门槛和代价仅为待真实基准校准的起点，不是已证明安全或最优参数。镜头运动、遮挡状态、尺度记忆尚未实施；真实成片改善尚未验证。
- 2026-10-06 全长验证已结束，退出 0，外层 1661.34 秒/内层 1658.31 秒；前缀 `B-offline-bidirectional-178.662s-20261006`。1787 采样＝656 身份观测＋81 轨迹推断＋1050 缺失；34 重提示、1656 非空蒙版、0 蒙版推断。5360 帧＝1801 观测＋632 桥接/推断＋2927 全景（97.57 秒，54.61%）。ffprobe 540×960/30fps/178.666667 秒/5360 帧，全片解码退出 0。关键帧 82/85/88/115/120/125/130/160/165/170 秒已查看：82/130 秒聚焦 B，85/88/165/170 秒仍全景，160 秒 B 遮挡取景混入前排人物；115–125 秒源镜头变化与目标离画不能当作全是跟踪失败。稀疏抽查不构成身份准确率。当前版本不达用户参考效果，不能作为改进成品验收；较旧观测门禁全长 2331 全景帧增加 596 帧，缺席策略不同，不能直接归因轨迹层退化。下一步诊断可见 B 缺口的路径断裂/锚点不足，不重跑此已完成任务。监护 b 本轮结束后删除，Stage 保持 In Progress。
- 2026-10-06 用户明确效果验收：参考本机 31.435 秒、720×1280/60fps 直拍，持续同一 B、稳定近景与大小、原片完整时保留头到脚；可见后排或短遮挡不得频繁全景。0.5 秒后全景仅是当前保护策略，不等于达标。已查看参考五秒采样联系表；这只是取景参考，不是当前源片身份真值。代码排查确认当前拼接仅填充双向一致路径中两个同身份锚点之间的真实检测节点；检测断裂、路径歧义或无后锚点仍不恢复。下一步据全长缺口逐段区分这些原因，再实施可复现修补，而非直接延长保持或降低身份门槛。全长任务仍运行，蒙版处理已超过 1551/1787；不重复启动、不修改该运行的配置。
- 2026-10-06：离线双向轨迹、推断姿态重放、两个预览入口及缺席 A（默认保持 0.5 秒后全景）已实现，状态 Implemented / Locally Verified（自动检查）。轨迹 RED 为 13 个缺实现断言失败，GREEN 13 passed；预览接线先 2 failed / 3 passed，CLI 接线先未识别实验参数失败，随后聚焦 19 passed。完整 analysis `421 passed in 10.35s`，退出 0；只读独立复核通过，无具体需修复项。未提交。
- 真实 30 秒首轮在受限运行环境连续报 `Xbyak::Error err=11`，会造成 Re-ID 特征不可用；已核对并停止该任务子进程，包装记录 `exitCode=-15` / 110.18 秒。失败日志前缀 `B-offline-bidirectional-30s-20261005` 保留，没有生成成功成片。
- 2026-10-06 沙箱外本机 CPU 30 秒重跑退出 0，外层 293.21 秒、内层 289.57 秒。前缀 `B-offline-bidirectional-30s-20261006`：300 采样中 211 身份观测＋16 轨迹推断＝227 几何采样；6 次可靠重获/蒙版重提示，294 非空蒙版、0 蒙版推断。900 输出帧＝607 观测＋119 桥接/推断＋174 全景（5.8 秒，19.33%）。ffprobe 确认 540×960、30fps、30 秒、900 帧、无音频，全片解码退出 0。三秒间隔 10 帧抽查聚焦主体仍为 B，遮挡处回全景；抽查不是身份准确率，全身与连续锁定仍未验收。
- 同配置全长 178.661807 秒已启动，会话 72613，实际文件前缀 `B-offline-bidirectional-178.662s-20261006`（文件名舍入不改变分析时长）；最新日志到 30.11 秒/302 采样，尚无完成报告。监护 `b` 每五分钟检查，正常无变化保持安静，完成后检查解码及第二排/缺席/后半段再通知。防空闲睡眠已附加，但不能保证合盖运行；禁止重复启动。
- Stage Status = In Progress。用户已批准固定五人＋离线全局轨迹＋双向拼接；缺席行为 A 已确认：短暂保持最后取景，超过安全窗口回全景。仅本机显式实验开关，不接入 KPR，不修改默认产品/iOS/云端，不上传、不提交、不覆盖旧输出。
- 已恢复专属 worktree 并保留全部已有未提交修改；analysis 基线 `380 passed in 11.12s`，退出 0。实施计划：`docs/superpowers/plans/2026-10-05-offline-member-trajectories.md`。尚未将新轨迹代码或真实成片描述为完成。

### EdgeTAM 技术链路升级（2026-09-10）

- 2026-09-29 用户批准直接评估专用遮挡/部位 Re-ID 路线。本机从官方 KPR 仓库 `e3e6ee2ffb74fd86a39518ce9a25ff91fbd973fa` 下载官方 Occ-PoseTrack 权重（SHA-256 `9bea1e6dd887fb7af8c2f154912cce846c8c809c4c2357df4b89282889b31a20`），隔离依赖安装后官方 demo 退出 0。为适配当前 Python 3.11/Matplotlib/PyTorch/timm，只在 ignored 的 `.local-ai/KPR` 做了上游兼容修补，产品代码未改。
- KPR 真实 B 后排评分失败：83–88 秒 6 个人工确认 B 候选中，仅 83/85 秒对开场 B 模板 Rank-1，为 2/6；加入同帧其他成员负姿态提示后仍为 2/6。84/86/87/88 秒 B 分数/最佳他人分数为 .603/.630、.556/.629、.576/.618、.590/.607，不能安全接入跟踪器。产物 `.local-ai/fancam-previews/B-kpr-scores-20260929/report.json` 与 `B-kpr-negative-scores-20260929/report.json`；不保存特征、不更新 gallery、不改阈值。这表明单换通用遮挡 Re-ID 仍受舞蹈域迁移/同造型混淆限制；下一步需要切换为离线全局五人轨迹约束/双向轨迹拼接，而不是继续更换单帧 Re-ID 或降低门槛。该轨迹架构尚未实施。

- 肩髋对齐诊断完成：probe-torso-20260929.py退出0，自检通过，36模板/候选中8个因肩髋置信度不足未裁切（包括B84/85秒）。B-torso-geometry-20260929/contact.jpg已视觉查看：B88秒躯干尺度恢复，但87秒仍被头发遮挡，单侧身开场模板与正面有外观差别。复用同一ReID、两端同肩髋裁切、诊断质量门槛0评分退出0；B83/86/87/88分别.3446/.2702/.1770/.3372；86秒另一个候选对B为.3818，未获得可靠区分。分数不能沿用整人阈值，但负例排序亦说明不能直接上线。未存特征、未改产品代码。
- 当前三条局部实验（全部姿态点提示、同框去背景、肩髋区域对齐）均未证明可靠恢复；停止叠加局部裁切/阈值试错，自动监护暂停。应向用户报告并选择下一范围：优先评估专用遮挡/部位ReID模型与代表片段真值基准（涉及新增模型，未批准下载），或保留旧链路、接受人工锚点。仅此视频小样本不证明现有模型绝对不可用；全长仍未达标。

- 实际ReID输入核对完成（view-reid-inputs-20260929.py退出0，无模型推理）：复用产品_crop/_prepare生成B-reid-inputs-20260929/contact.png，顶行原输入、底行同框遮罩，均真实128×256。88秒框顶部由高举手臂占据，B头/躯干在张量中明显更小且偏右；遮罩删除前景同时也有躯干内部孔洞。83–86秒存在侧背身/下肢原片截断，故单一完整侧身开场模板与查询并未身体对齐。该图支持尺度/布局差异与遮挡、漏分割同时存在，不能仅归因模型不先进，也不能把低保留比例全当漏分割。下一项可做同身体区域对齐的局部特征诊断（模板/查询同用肩髋区域，姿态归属先核对），对照整框两臂及他人负例；这是待验证假设，不改默认取景、身份库或阈值。尚无产品修复。

- 88秒输入分布只读核对：原检测框内蒙版保留像素比例仅.192（上/中/下三段.168/.265/.144），开场B模板.509（.524/.602/.402）；83–87秒分别.508/.499/.545/.593/.336。此比例不是人体可见率或分割准确率，无法独立区分真实遮挡与漏分割。现有ReID `_prepare`把整个原框缩放至128×256，黑背景也进入单一全局特征；本地模型yml确认single embedding及[1,3,256,128]输入，没有额外可见性输入。这支持查询/模板有效像素与身体布局明显不同的解释，但尚不证明模型训练不支持遮挡。未改代码或重跑模型。下一步查看实际128×256查询/模板输入与同时间原裁切，辨别高举双臂导致身体缩小、遮挡和漏分割贡献；不直接把.192转成新门槛。

- 同预处理开场模板评分完成：`.local-ai/score-visible-20260929.py`退出0，31候选（6个已视觉核对B位置）对5个开场模板；两臂均仅诊断绕过清晰度门槛，遮罩臂模板/查询统一黑背景、保持原框，不学习或存储特征。83–88秒B的原图→遮罩分数为.562→.654、.517→.621、.456→.587、.310→.349、.466→.521、.428→.384。五例升高但88秒下降，同帧候选1的B分数.395反高于真实B的.384；因此简单背景清除不构成可靠后排恢复，不能接入产品或下调门槛。产物B-visible-scores-20260929/scores.json及逐候选叠图；仅开场模板不代表动态gallery结果，其余非B标签须逐图确认而非自动当真值。下一步针对88秒核对候选1遮罩归属及B保留区域，区分分割残缺与整人ReID对局部输入不适配；按系统化调试重分析，不堆新阈值。无后台任务，无新成片。

- 开场模板蒙版准备完成：`.local-ai/probe-template-masks-20260929.py` 退出0，CPU复用现有RTMDet/EdgeTAM，5人检测断言及蒙版形状/非空检查通过。产物 `.local-ai/fancam-previews/B-template-masks-20260929/` 含A–E蒙版、预览及原检测框report.json。逐张视觉核对主体分别对应开场从左至右A–E，B为左侧第二人，未见明显整人混入；边界并非人工像素真值。没有持久化特征或更新身份库，也未重跑83–88秒查询分割。下一步可用这些模板与既有查询box蒙版，保留原检测裁切范围、统一背景处理，比较整人/遮罩分数，同时补同帧其他人负例；清晰度预门槛若诊断绕过须两臂一致，不能将遮罩边缘增加的清晰度当身份质量。当前无后台任务，尚无评分结果。

- 2026-09-29后续只读复核83–87秒双提示蒙版：仅框主体均主要落在B；加全部身体点在83/84/86/87秒可见额外跨人碎片、85秒躯干孔洞增多。此为图像抽查而非像素真值；不能宣称仅框已足够干净。核对SAM2ImagePredictor.set_image契约要求RGB/HWC/0–255，现有脚本BGR转RGB符合；predict使用原像素XYXY框与XY点，未发现这部分接口错用。没有重跑模型或改产品代码。下一步优先使用现有仅框蒙版做模板与查询相同预处理的受控ReID对照（另需生成模板蒙版并视觉核对，不能只遮查询图）；全身体点方案暂不推进，不随机调整阈值。仍无新身份评分或新成片。

- 可见区域实验首轮：本机6帧姿态诊断退出0，每帧133点；6帧×2种提示的EdgeTAM单帧分割诊断退出0。88秒视觉对照发现框+所有高置信身体点的蒙版比仅框更碎，且覆盖其他成员局部，不能作为身份特征输入；仅框主体较集中但仍非完整干净蒙版。84秒姿态点主要落在B侧背身，未证明姿态置信度等于可见性。保留 `.local-ai/fancam-previews/B-visible-pose-20260929/` 和 `B-visible-mask-20260929/`；没有计算或存储新身份特征，没有改默认产品代码。diff check退出0；模型仅有依赖弃用警告。下一步检查其余样本并核对单帧分割输入/蒙版输出，再评估可靠局部提示，禁止直接将全部姿态点当正提示接入产品。当前无后台任务，Stage未验收。

- 2026-09-29用户批准可见区域特征本机对照实验，Stage Status = In Progress。范围：复用已安装姿态/分割模型，保留整人ReID基线；不下载、不上传、不提交、不改变默认跟踪或学习低可信模板。先核验83–88秒已确认B候选的姿态归属，再决定可见区域提取方式；姿态置信度不等于可见性或身份。验收：源图人工归属核对、与同帧遮挡者负例对照、相同预处理的模板/查询评分，不能以最高分或接受数代替准确率。当前先执行几何诊断，未声称修复或新成片；旧输出保持，实验可直接弃用。

- 2026-09-29模板对照退出0，332.16秒，基线22/110不变。83–88秒B样本首模板/最佳近期分数分别.563/.697、.517/.594、.456/.535、.310/.562、.467/.583、.428/.580；近期模板六例均更高，但五例仍未达到既有身份门槛。不能将此归因成仅缺近期模板，也没有证据支持扩大gallery或降低门槛。当前诊断已结束，无后台推理。建议下一项局部架构实验：利用已安装姿态/分割链路提取目标可见区域，进行遮挡感知特征对照；原整人ReID保留基线，低可信结果不学习模板、不自动声明重获。该变化超出当前观测门禁修补，待用户确认后实施；不下载新模型、不云端、不提交。监护暂停以免反复重跑已完成诊断，Stage未验收。

- 模板证据核对：旧trace-template-origin只跑至72秒且未启用身份分离，不能代表当前83–88秒模板覆盖。复用现有只读trace，新增首模板/近期模板逐项相似度字段，不保存特征、不改变tracker输入；新运行 `B-template-coverage-20260929` PID11247/会话24298，从0至91秒、记录80–91秒。防空闲睡眠已附加。此运行用于区分模板分数而非重跑已完成渲染，旧输出保留，尚无结果。

- 2026-09-29精确候选裁切复核：按已存检测框从原片提取84.000579与88.004579秒（ffmpeg均退出0）。84秒B侧背身、头发遮脸、脚部在原画面下边界截断；88秒B位于后排，候选矩形明显混入前排白衣成员。两者不是同一种低质量问题：前者有姿态/截断变化，后者有跨人污染。仅凭清晰度或整体ReID最高分无法恢复可信身份，不能直接放宽阈值。产物为ignored B-exact-crop-84/88-20260929.png；未改产品代码、未重跑模型。后续模板比较须分别标记这两类场景，尤其检查88秒前景混入是否主导特征；尚不能把模板覆盖不足当已确认根因。

- 2026-09-20低质量受控评分退出0，390.00秒，基线保持22/110接受；166个baseline缺特征候选均可额外生成特征（不是166个身份恢复）。按源图位置核对的83–88秒6个B候选：own/other依次.697/.435、.594/.412、.535/.367、.562/.350、.583/.387、.580/.362，仅83秒满足既有.65且领先.20的外观条件；87秒另有置信度.562不足。说明清晰度预过滤确实丢证据，但单纯移除过滤不能解决整个缺口，禁止据此直接降低默认阈值。额外特征未送入tracker/gallery，未改产品代码；无后台任务。下一项应对照同一批真实B裁切与开场/近期多视角模板，区分裁切截断/运动模糊及视角覆盖不足，评估受保护的短时轨迹证据；不得把外观最高分当正确身份或继续堆阈值补丁。

- 已启动低质量特征受控评分 `B-low-quality-scores-20260920`，PID9026/会话36900，复用ignored trace脚本。仍以原始门槛特征更新tracker/history；只对80–91秒baseline缺特征裁切临时绕过embedder清晰度预门槛计算诊断分数，随后恢复门槛，额外特征不送入tracker或gallery、不持久化。比较同一帧各候选对B及其他gallery的分数；默认产品代码不变。防空闲睡眠已附加，结果未出，不重复启动。

- 2026-09-20可见后排诊断退出0，339.48秒；80–91秒22/110接受。83/85/86/87/88秒仍有B附近临时分配，但embedding为空、可信状态不更新。对照源联系表中B所在右侧候选，精确时间重新解码计算原始裁切质量：83.016=.02012、84.001=.00995、85.002=.01219、86.003=.00536、87.004=.01381、88.005=.02717，均低于embedder的.03推理前门槛，裁切尺寸均远大于最小尺寸。这支持“清晰度预门禁在模型推理前丢弃可见目标特征”这一局部原因，而非模型已推理但认错；并不证明低质量特征可安全使用。89.006秒另有检测置信度.647低于.7，90.007秒连续确认仅2帧，说明不是单一原因。未改产品门槛，无后台进程。下一步仅对上述低质量裁切执行受控特征推理、与同帧其他成员和既有gallery分数比较，评估可否分离观测特征与模板学习质量要求；不得直接降低默认门槛。

- 2026-09-20恢复推进：已查看82–90秒与159–167秒源帧联系表，B在多个后排采样画面可见，不能用115–130秒离画解释这些缺口。确认没有遗留诊断/渲染进程后，复用只读脚本启动0–91秒历史状态、80–91秒详细归因；新前缀 `B-visible-backrow-trace-20260920`，PID3529/会话38137，临时防空闲睡眠已附加。只调整ignored脚本的记录区间/输出名，不改产品逻辑，不覆盖此前结果；尚无最终诊断结论。

- 当前路径115–130秒归因退出0，480.29秒，150样本仅6接受。118.001/120.003秒各仅1检测，B相似度.260/.307、竞争.593/.698，实际分配代价100；123.206秒B候选.868、竞争.356，虽重叠仍正确接受；124.007秒3候选均竞争更强；126/129秒多数或全部特征缺失。115–130秒原视频三秒采样联系表显示原片含单人近景/镜头变化，部分画面根本没有可见B，而非始终五人固定机位。因此该长缺口不能全部归因后排跟踪失败，更不能强制持续锁框或放宽重入。样本联系表不等于整段逐帧真值；下一项应改查82–90秒等B实际可见的后排片段，先核对源画面再跑模型。无产品代码修改，无后台进程，旧结果保留。

- 已启动当前身份路径只读归因 `.local-ai/trace-backrow-20260917.py`，PID33662/会话24672，前缀 `B-backrow-trace-20260917`。从0秒建立真实状态至130秒，仅记录115–130秒候选几何、质量/相似度、安全裁切判断、实际分配代价与确认状态；包装原分配求解器但不更改其结果，不保存特征，不运行蒙版/渲染。临时防空闲睡眠已附加。不得重复启动；完成后用候选框对照源画面定位具体拒绝入口。产品代码未改。

- 后排归因只读检查：既有重叠消融逐采样数据（非当前生产逐帧追踪）在115–130秒仅6/150接受，旧分离路径124/150为无临时分配；消融连续缺口115.01–123.11、123.31–129.61秒，另82.82–89.51、160.21–169.90秒长缺口。渲染源码最多桥接5秒、短持有0.5秒，蒙版延续最多1秒，因此这些长缺口不能仅靠取景平滑消除。未证明当前成片各帧原因完全相同，也未证明蒙版串人；下一步应记录当前身份路径在115–130秒的候选分配/重入拒绝原因（从开头建立状态，不能截段冷启动），再对照源帧。旧Diagnostic的overlap_gate分类已不适用于新的观测门禁，不得直接重跑误用。此次没有改产品代码、没有启动重复渲染。

- 2026-09-17观测门禁全长退出0，外层1561.88秒、内层1558.41秒；656/1787可信观测、34重提示、1656非空蒙版、181蒙版推断、837几何采样。5360输出帧=1686观测+1343桥接/推断+2331全景（77.7秒、43.49%）。相对前版403观测/2845全景，回退减少514帧约17.13秒，但仍比旧r4的2080全景多251帧。ffprobe确认178.667秒540×960/5360帧，全片解码退出0。
- 五秒间隔联系表仍见前排遮挡、多人入画和大量全景；部分取景中B受遮挡或偏离中心，不能宣称后排持续锁定、全身验收或身份准确率。此次局部改善不等于成品达标。全长运行已结束，不重启；下一项只读归因后排代表片段，区分缺观测、推断桥接与蒙版偏移后再决定代码修改，禁止随机放宽阈值。成片前缀 `B-observation-gate-full-20260917`，旧产物保留，未提交。

- 2026-09-17正式观测门禁30秒验证退出0，外层313.81秒、内层310.08秒；211/300可信身份（前版129）、6重获/6重提示、294非空蒙版、26蒙版推断、237几何采样。900输出帧=607观测+269桥接/推断+24全景；ffprobe 540×960/30秒/900帧及全片解码退出0。逐秒联系表对比未见明显新增串人，6秒前景遮挡及29秒全景仍在；采样接受数不是独立身份准确率，未证明全长第二排问题解决。
- 同配置全长178.661807秒已启动，前缀 `B-observation-gate-full-20260917`，wrapper PID19943/worker PID19945，会话36967；临时防空闲睡眠附加wrapper。旧视频保留，监护b跟进新运行，不重复启动。完成后必须检查报告、解码和后排/交叉画面；未提交或验收。

- 2026-09-17重叠单变量消融退出0、704.65秒：当前分离403/1787、观测门禁消融656/1787、旧r4 899/1787；新增256、丢失3，净增253。按十秒桶选择新增恢复框的16帧抽查仍为B，包含后排/交叉；不是全片准确率。确认模板安全门禁与观测门禁耦合是可修复因素，缺特征仍未解决。
- 用户询问是否可正式修改，沿用已批准范围实施：已有身份锚点且满足原外观区别性/连续确认的观测不再仅因重叠拒绝；模板学习仍用完整安全门禁，无锚点仍禁止重叠建立身份，长间隔重入门禁不变。重叠中恢复不触发蒙版重提示，pending_reseed等下一次安全可信裁切再发事件。新反例先2失败37通过，修复后analysis 380 passed（6.87秒，退出0），diff check退出0。修改尚未提交。
- 已启动正式实现30秒CPU端到端验证：前缀 `B-observation-gate-30s-20260917`，wrapper PID72784/worker PID72786，会话4465，仍用ignored脚本run-separated-b-20260916.py。旧视频保留，不重复启动；需要检查延后重提示事件与画面后再跑全长。未宣称第二排问题解决。

- 全长归因退出0，656.15秒：403接受、354质量/缺特征、601无临时分配、106连续确认、308重叠门禁、15外观区别性拒绝。旧接受而新缺失515样本中：209质量/缺特征、200重叠、82确认、14区别性、10无分配；另19为新接受旧缺失。旧接受不等于独立真值，以上是控制流归因，不是误拒准确率。123.206秒原帧可见B与邻人交叉，旧B框存在而新路径被重叠门禁拒绝；源码将_safe_template直接用于_confirm_identity，混合模板学习与观测使用条件。
- 已启动本机单变量消融 `B-separated-overlap-ablation-20260917`：共用检测/特征，比较旧r4、当前分离、仅观测检查忽略重叠的实验子类。模板学习、长间隔重入安全门禁、特征质量、外观区别性与三帧确认不变。只修改ignored诊断脚本，未修改产品代码或默认规则；先检查新恢复框是否真为B，不能仅凭接受数增加推广。旧归因产物保留。

- 分离/重提示全长已结束，退出0；外层墙钟20215.53秒，内层perf_counter报告1692.02秒，两者时钟口径不同且期间有长停顿，不能将墙钟直接当纯推理耗时。178.667秒、540×960、30fps、5360帧；ffprobe和全片解码退出0。39重提示、1662非空蒙版、173蒙版推断；仅403/1787可信身份、576几何采样。输出2515聚焦=1018观测+1497桥接/推断，2845全景（94.83秒、53.08%），比上一版2080增加765帧/25.5秒。十秒联系表多处新增全景，第二排连续性未解决，当前实验不作为改进版交付，旧默认路径仍保留。
- 按系统化调试回到归因，未继续修改阈值。新只读同帧诊断 `.local-ai/diagnose-separated-20260917.py` 已启动，输出前缀 `B-separated-reasons-20260917`：对比旧可信路径与分离路径，分别统计无临时分配、缺特征/低质量、重叠门禁、外观区别性和连续确认阻断；只存几何/原因，不存特征。此为新结构首轮真实退化；需先用真实原因证据决定修复，不重复渲染成功实验。

- 2026-09-16分离/重新提示30秒探针退出0，279.14秒；300采样、129可信身份、9恢复/9蒙版重提示、294非空蒙版、22蒙版推断、151可用几何。输出900帧=358观测+518桥接/推断+24全景，540×960/30fps/30秒；ffprobe及全片解码退出0。逐秒联系表与旧30秒相比未见明显新增串人或回退，但6秒前景遮挡和29秒全景仍在，可信观测从旧182降为129，不是身份准确率改善证据。
- 真实reset/reseed接口已通过，已启动同参数全长178.661807秒实验，输出前缀 `B-separated-reseed-full-20260916`；脚本仍为`.local-ai/run-separated-b-20260916.py`，旧30秒及旧全长均保留。重点检查第二排/交叉遮挡，不用更多推断帧掩盖身份缺失。尚无最终退出状态，监护继续，未验收。

- 2026-09-16用户确认实施“临时轨迹与可信身份分离＋重获后重新校准蒙版”，重点验收第二排遮挡后仍恢复B。Stage仍In Progress，本地实验范围，无新模型/云端/人脸/提交。规格及原实施计划追加已批准范围，不重走确认。
- 已实现显式实验开关 `--identity-state-separation --reseed-on-reacquire`：临时运动框/时间不刷新可信身份框/时间/gallery；只有安全且有区别性的外观可更新可信状态，失去可信观测后连续三帧恢复。无初始模板需三帧一致建立；运动时钟独立，防止可信冻结导致临时轨迹0.6秒后停止。仅恢复事件的原检测框作为重提示，不使用WholeBody扩框或预测框；蒙版按恢复边界分段，重提示前reset_state清除旧记忆，保持每采样帧一次输出。旧路径默认不变。
- TDD证据：前三个状态分离用例先失败后通过；新增独立运动时钟反例先1失败35通过再修复；恢复回调用例先失败，分段传播用例覆盖清记忆、边界无重复/遗漏、无恢复不清记忆、非法计划拒绝。最终analysis 377 passed（6.26秒，退出0），diff check退出0。尚未证明第二排真实效果。
- 已启动30秒CPU/10fps/WholeBody真实端到端探针，输出前缀 `B-separated-reseed-30s-20260916`，脚本 `.local-ai/run-separated-b-20260916.py`、会话18718；日志/退出状态/新MP4均ignored。不得重复启动或覆盖旧视频。先确认真实模型reset/reseed和画面，再决定全长对照；测试不替代Stage验收。

- 2026-09-15新版全长成片已完成：`B-edgetam-gallery-guard-full-20260915.mp4`，退出0，1689.74秒（28分10秒）；ffprobe确认178.667秒、540×960、30fps、5360帧，全片解码退出0。身份899/1787观测，29蒙版推断，928几何采样；输出3280聚焦帧=2243观测+1037桥接/推断，2080全景回退帧（69.33秒、38.81%），比旧版1963回退帧增加117帧。身份准确率仍null、全身未验证。十秒间隔联系表显示后段B取景较旧版改善，但多处全景及遮挡/多人入画仍在，不满足连续稳定成片验收。
- 本轮结论：模板污染入口和局部串人有改善，整体目标未完成。第三轮局部修复之后暂停继续叠加阈值补丁；建议下一步先评审分离临时运动轨迹与可信身份状态、可靠重获后的蒙版重提示，以及全片双向一致性校验的结构方案，不未经确认实施架构变更。当前无后台渲染，监护b暂停，旧产物保留；未提交、推送、上传或部署。

- r4全长同帧对照完成：退出0，663.23秒，旧1056/1787接受、新899/1787接受（非身份准确率）。70–92秒共220个采样，旧新均188接受、几何差异0，消除了r3在这一段引入的退化。5秒联系表125/130/135/140/145秒的新框回到B，而旧框指向其他成员；但其他时段仍有缺失，尚无独立逐帧身份准确率，不能验收。相对r3有明确恢复及局部防串人改善，不继续叠加阈值补丁，先验证成片。
- 已启动同源全长CPU/10fps/WholeBody/identity fusion/mask continuity渲染，输出新前缀 `B-edgetam-gallery-guard-full-20260915`，wrapper PID10329、worker PID10330，附加进程生命周期防空闲睡眠；旧成片不覆盖。状态与完整日志落ignored目录，当前尚未结束；完成后需ffprobe、全片解码与关键帧抽查。监护b继续每5分钟检查此新运行，结果不变不重复通知。

- 补充模板来源追踪r2已完成（退出0，308.62秒）：D在70.403663秒确实写入x=.51287、width=.23466的交叉区域模板；下一采样70.503763秒，D对该区域的.782相似度直接来自这条新模板，随后70.804063秒又写入B区域。与前次逐候选分数和原帧对照共同确认“弱位置关联→错误模板→外观自增强”的具体路径。本次模板学习保护针对该入口。全长r4在检查时仍运行，已处理至115秒，未取得最终退出状态，不重复启动。

- 2026-09-15 模板来源追踪退出0，268.35秒：71.505秒对B候选产生.932相似度的D模板，来自71.405秒D接收的B区域；D首模板来自4.004秒白衣成员区域，并非开场模板。补充追踪 `B-template-origin-20260915-r2` 正在记录全部模板更新与60秒后来源，Python PID4191（临时防空闲睡眠），不得重复启动。当前证据指向交叉时错误关联被写入gallery后自增强，不足以归因所有失败。
- 已用70.404秒 own=.395/competitor=.645 的分数关系构造模板学习反例：先1失败31通过；strict路径新增“模板必须比其他身份更相似”保护，所有学习许可在本帧任何gallery更新前计算。不改变检测、模型、短时关联门槛或长时重入阈值；无模板的初始建立逻辑未改。analysis 367 passed（6.63秒，退出0），diff check退出0。此为第三轮有效修复尝试，真实效果未验证；若仍无整体改善，应暂停局部补丁并讨论结构方案。
- 全长同帧对照 `B-identity-compare-20260915-r4` 已启动（Python PID5357），旧基线显式关闭竞争否决及本次模板保护，当前路径启用二者；共用检测与特征。日志/状态/逐采样结果/联系表均在ignored目录，旧产物保留。尚无新渲染视频，不宣称全程锁定成功；完成后重点核对71秒附近和123秒以后的身份及连续性。

- 71秒退化诊断完成，退出0；墙钟8298.24秒包含期间暂停/调度间隔，不能当纯推理耗时。71.505秒原帧中B仍可见，对应候选x=.468、y=.271；其与B动态gallery相似度.773，与索引3动态gallery却为.932；B开场seed为.667，而索引3没有开场seed。B可信更新时间停在68.402秒，长间隔重入因竞争gallery领先失败。这确认实际阻塞来自身份库之间的证据冲突，而非该帧检测不到B；其他身份库如何混入B外观仍需追溯。禁止继续单纯调整否决阈值：缺失初始锚点的身份模板及跨身份模板更新可信性需要统一处理。当前无诊断进程，新成片尚未生成。

- r3全长同帧对照退出0、637.18秒：旧1056/1787接受，新669/1787。5秒联系表在125–145秒部分采样中新绿框回到B，旧红框仍为他人；但75–90秒多个原来正确的B红框失去新绿框，出现明显连续性退化。因此属于局部防错改善、整体未通过，不直接将当前分支重渲染作为优化成品交付。不能以减少接受来宣称准确率提高；需要继续区分竞争gallery污染与真实遮挡，避免扩大否决造成大量漏跟。

- 首次错配证据追踪完成（135秒，退出0，478.48秒）：123.106秒长间隔重获B；123.307秒仍匹配B；123.407秒B被遮挡、检测仅余4框，短时位置关联改选蓝外套成员，own=.363、另一成员=.748，随后该干净但错人的裁切进入B gallery。源码与源画面对照确认这一具体切换，不代表全部丢失都已归因。此前仅检查竞争相似度≥.9，因此遗漏此例。以实测分数构造回归先失败，再补入既有区别性门槛（竞争≥.65且领先≥.20）的否决分支，不把否决当自动重入、不放宽重入门槛。已启动 `B-identity-compare-20260913-r3` 全长同帧验证，旧产物保留，未取得真实改善结果。

- 2026-09-13 r2同帧全长对照完成：退出0、641.93秒，旧/新均1056/1787接受，逐采样框差异为0。竞争身份否决修复虽通过合成测试，但**对当前视频没有改善**。5秒联系表在125秒附近已出现蓝外套成员进入B身份框，130秒附近白衣成员入框，随后身份继续跳变；不能归因于渲染独有问题。下一步应追查首次错误关联前的可信模板与运动证据，不能再以该补丁直接重渲染宣称优化。

- 对照脚本首跑退出1（3.01秒）：slots几何对象不支持vars，且启动入口缺少multiprocessing main保护。已修复诊断脚本，旧日志保留；实际重跑输出前缀为 `B-identity-compare-20260913-r2`，已确认进程存在并输出第1个样本。监护 automation `b` 每5分钟检查；任务PID附加临时防空闲睡眠。真实结果尚未取得，不视为新版成片交付。

- 2026-09-13 用户要求修复全长中段丢锁，Active Task 改为全长身份漂移诊断。合成反例复现短时关联缺少竞争身份否决：候选与当前目标相似度0.4、与另一身份1.0，但位置匹配仍被接给当前目标并可能更新gallery。新增 strict 路径冲突否决，复用既有强外观0.9及领先差0.08，不放宽重入或模板门槛。反例先失败再通过，analysis 365 passed（6.84秒，退出0），diff check退出0；这只证明契约修复，尚不能归因整个真实全长串人。
- 已启动全长178.661807秒/10fps同帧对照：旧逻辑与新逻辑共用一次检测/embedding，B不变，不运行姿态/蒙版以隔离身份层；本机输出前缀 `B-identity-compare-20260913`（日志、逐采样几何、红旧绿新联系表、退出状态）。当前运行中，不能用接受采样数代替身份准确率，也尚未生成新的最终成片。旧成片保留。

- 全长实验已完成并于 2026-09-12 交付查看：退出 0，外层耗时 1637.43 秒（约 27 分 17 秒），输出 178.667 秒、540×960、30fps、5360 帧，全片 ffmpeg 解码退出 0。身份接受 1056/1787（59.09%，不是准确率），29 蒙版推断采样；3397 聚焦输出帧（2443 观测、954 推断）、1963 全景回退帧（约 65.43 秒，36.6%）。每 10 秒联系表显示多处全景，并在后半段出现其他成员占据取景中心、B 偏离取景的问题，不能宣称全程锁人正确；不通过 Stage 验收。产物 `B-edgetam-continuity-full-20260912.mp4` 为用户要求的现状全长效果，不替换已保留版本；运行已结束，不重启成功进程。

- 用户要求先看当前全长效果：2026-09-12 已启动原片 178.661807 秒、B、CPU、10fps、WholeBody+identity fusion+mask continuity 全长测试，不改参数。输出前缀 `B-edgetam-continuity-full-20260912`，日志及完成退出状态分别为 ignored `.log`/`.status.json`。当前运行中；本次仅展示整体实验效果，不以短片未验收为理由阻止用户查看全长，不等同于 Stage 验收。

- 2026-09-12 短时蒙版机位连续性已实现为显式 `--mask-continuity` 实验开关（默认关闭），不改身份关联/gallery。可信框与蒙版对齐后，最多从最后身份观测延续 1 秒，采样间隔≤0.2 秒、IoU≥0.5、双向尺度比≤1.5；异常链路立即解除，必须重新与身份框对齐。保持身体范围尺寸平移，推断采样及相邻插值帧计入 inference 而非身份观测。新增 6 测试先失败，38 聚焦通过；analysis 363 passed（5.71 秒、退出 0）。
- 同配置真实 CPU/WholeBody/10fps/30s 运行退出 0、294.33 秒：182/300 身份采样接受、294 非空蒙版、仅 3 个蒙版推断采样，185 个可用几何采样；900 输出帧中 876 聚焦（532 观测、344 推断/桥接）、24 全景回退。产物 `B-edgetam-continuity-30s.mp4` 全片解码退出 0。逐秒抽查仍有前景遮挡和尾部全景，**未解决结尾问题、未通过 Stage 验收**，不替换 v5、不启用默认开关。下一项诊断身份重获后的蒙版重新提示/校准；不能把 876/900 当作身份准确率。无后台任务。

- 2026-09-12 恢复核验：修复后 `B-edgetam-wholebody-fixed-30s.mp4` 已生成，ffprobe 确认 540×960、30 秒、900 帧；ffmpeg 全片解码退出 0。原运行会话失效，最终聚合报告和退出码未取得，不补写耗时或身份/回退帧数。逐秒联系表显示中段跟随恢复，但约 6 秒前景遮挡、29 秒全景回退；不作为验收版、不替换 v5。此前本轮回归 357 passed（6.32 秒，退出 0）。
- 同源 30 秒/10fps 尾段诊断退出 0：28.712 秒仍接受 B，随后至 29.913 秒未接受。目标附近检测框仍在，但多数 embedding 缺失；29.313 秒附近候选 similarity=0.767、lead=0.292、运动距离 0.138 小于半径 0.160，被失联超过 0.6 秒要求 similarity≥0.8 的规则拒绝，且未通过安全模板门槛。不能凭此直接放宽阈值。当前融合在 identity box 缺失时舍弃蒙版，无法提供短时连续证据；尾段也缺少双端桥接所需的右侧重获观测。下一项为蒙版连续性与身份重校验协同验证，保留模板冻结并测试前景遮挡/串人反例。全长与独立视觉验收未完成；诊断已结束，无后台进程。

- 后续同帧消融（30s/10fps，检测和特征只计算一次，退出 0，118.16 秒）：无模板保护 156/300，仅严格重入 156/300，仅模板保护 62/300，两者均开 62/300。1194/1194 有效特征的清晰度分数低于新增的 0.5 门槛；该分数不是身份概率，既有 embedder 有效门槛为 0.03。新增门槛导致 gallery 无法正常建立，是当前代码覆盖退化的已确认因素。该版本包含此前真实视频运行之后增加的初始化保护，不能将 62/300 与此前 166/300 直接视为同版本结果。
- 已按测试先失败再修复：gallery 共享 `MIN_REID_EMBEDDING_QUALITY`，保留重叠与检测置信度保护；严格三帧重入保留原强外观候选条件，不再意外要求其也满足弱外观分支的更大领先差。357 passed（6.31 秒，退出 0），diff check 退出 0。
- 修复后 30s/10fps 同帧对照完成（116.66 秒，退出 0）：无保护 156/300、仅严格重入 156/300、仅模板保护 197/300、模板保护+严格重入 182/300。保留完整保护的路径从修复前 62 增至 182 个接受采样点，未取消遮挡保护或三帧要求。它仍有 118 个未接受样本，不能代表独立身份准确率，也不能推算最终 MP4 回退帧数。本轮没有重渲染 EdgeTAM/WholeBody 成片，下一项为同配置端到端重渲染和视觉复核；当前无运行进程。

- 2026-09-11 后续实施：加入重叠/低质量 gallery 冻结、可选严格三帧重入，以及 WholeBody 可靠关键点外扩取景；实验 CLI 使用 `--identity-fusion --wholebody`，默认 10 fps。新增初始化重叠与重入污染保护已自动验证，但在本次真实进程启动后落盘，不能算入该次模型运行证据。
- 真实联调首次退出 1：MMPose 初始化将全局 registry 改为 mmpose，导致第二帧 RTMDet `PackDetInputs` 查找失败。新增作用域恢复回归先失败，再以 `DefaultScope.overwrite_default_scope` 隔离修复；重跑真实流程退出 0。最新 analysis 为 355 passed（5.87 秒，退出 0），diff check 退出 0。
- WholeBody + EdgeTAM CPU/10fps/30s 实际结果：280.27 秒，300 样本，166 身份接受及姿态估计、294 非空蒙版；900 输出帧中 720 聚焦（484 观测、236 桥接）、180 全景回退。逐秒联系表显示约 10–14 秒及末尾回退。相比前次融合的 33 回退帧发生明显连续性退化，**不作为升级成功、不替换 v5、不推进全长验收**。产物 `.local-ai/fancam-previews/B-edgetam-wholebody-10fps-30s.mp4` 仅实验对照。该次运行已结束，无后台渲染任务。
- 下一项必须先做同帧消融，区分采样率、gallery 保护及严格重入造成的覆盖损失；不能直接放宽阈值或把非空蒙版当作身份正确。完整五状态确认事件、可靠重锁后的蒙版重提示、独立全身/身份指标仍未完成。

- 最新对照：固定相同采样帧后，官方 JPEG 与 LazyFrames 输入平均绝对差约 0.0056（JPEG 编码差异）；官方加载器在 MPS 同样产生全画面异常蒙版。此前将失败归因于初始化/缩放并不充分。相同实验 CLI 改 CPU 后，1 秒测试 5/5 有效人体区域、30/30 正常取景、6.12 秒、退出 0。CPU 30 秒完成：87.92 秒、147/150 非空蒙版、794/900 取景帧、106 全景回退帧，退出 0；逐秒抽查约 9–11 秒全景、12–14 秒裁脚，未通过产品验收。MPS 暂为未验证后端，尚未证明数值异常具体算子。
- 2026-09-11 新增检测/Re-ID 与蒙版几何融合：蒙版不能独立确认身份、不能缩小完整检测框，拒绝巨大/错位蒙版扩展镜头。6 项新增测试通过，analysis 回归 345 passed（6.40 秒，退出 0），diff check 退出 0。CPU 融合 30 秒完成，150.16 秒、退出 0，身份关联 100/150，867/900 取景帧（571 观测、296 插值/保持）、33 全景回退帧；结尾仍丢失，未优于 v5 连续性。该次旧报告 `nonemptyMasks=100` 实际为融合接受数，已修正 CLI 统计字段区分原始非空蒙版与接受几何，修正未重跑模型。沿用现有身份关联启发式，未完成新的模板冻结状态机及 WholeBody，不代表身份准确率验收。
- 原片 9–14 秒逐秒对照：B 的脚本来就在源画幅外，不能将该片段全部归为输出裁脚错误，也不能通过裁切恢复。CPU 融合片段保留为 `.local-ai/fancam-previews/B-edgetam-fusion-30s.mp4` 实验对照，不替换 v5。下一步为遮挡模板冻结与连续重入；全长和独立身份/头脚指标未验证。
- 官方完整权重 SHA-256：`ed2d4850b8792c239689b043c47046ec239b6e808a3d9b6ae676c803fd8780df`。

- 新增 `lazy_frames.py` 和实验 `edgetam_preview_cli.py`：两帧缓存按需解码，前向传播保留 32 帧非条件记忆；未接入最终身份融合。缓存回访测试通过，analysis 回归 339 passed。首次 30 秒实验退出 0 但仅 1/150 非空蒙版，全部全景回退，明确不通过。
- 历史 MPS 实验：PIL 缩放和最大连通区域过滤未解决异常；30 秒运行退出 0、61.39 秒，仅 5/150 非空蒙版、900/900 全景回退。已完成官方加载器对照，当前采用 CPU 推进，不推荐失败实验产物替换 v5。

- 2026-09-11 短序列探针：官方源码 revision `7711e012a30a2402c4eaab637bdb00a521302c91` 已完整取得。跳过会被完整 checkpoint 覆盖的骨干预训练下载后，严格加载成功。真实源 1 秒/5 帧、同一完整人物初始化框：CPU 5/5 非空蒙版、2.210 秒；MPS 5/5 非空蒙版、2.697 秒，两次退出 0（时间包括初始化帧与传播，不含模型构建）。这只证明短序列可运行，不证明身份准确、长遮挡恢复或全长性能。
- 首次较紧初始化框的 MPS 探针仅 1/5 非空蒙版；扩大到包含头部后 MPS 和 CPU 均 5/5，不能把首次失败归因于 MPS。后续初始化必须采用实际检测完整框，并验证蒙版传播覆盖。当前尚未完成完整链路接入或升级版成片。

- Stage Status = In Progress。用户已确认方案 A、核心架构及数据流状态机，授权继续实施，无需逐个普通 Task 再次确认。
- Active Task：CPU 目标蒙版与检测/身份校验融合及 30 秒对照；随后接入 WholeBody 全身范围、稳定镜头控制及全长成片基准。
- 已落盘设计 `docs/superpowers/specs/2026-09-10-edgetam-fancam-design.md`；新增依赖隔离安装到 `.local-ai/edgetam-deps`，安装退出 0。官方源码和权重已取得并严格加载，详见上述探针证据。
- 官方加载器一次性堆叠全视频浮点帧，180 秒/10fps/1024 分辨率输入约需 21 GiB，已接入按需解码及两帧缓存。模型文件大小 56,116,523 字节，哈希见上。
- 用户随后确认调整：当前优先在本机实现完整产品功能，120 秒处理目标暂不作为阻塞门槛；冷启动与热运行仍分别记录，首次依赖安装/模型下载单独报告。
- 当前 macOS 打通功能；未来移动端上传后服务端推理。设备后端可替换，当前不部署云资源。10 fps 为初始实验配置，只有质量验证通过才允许采用更低采样率。
- 保留现有 v5 预览作为对照和回退。候选运行环境与模型位于 ignored 本机目录；不升级现有运行环境、不覆盖已有未提交修改、不自动提交或推送。
- 验收分别报告真实身份观测覆盖、插值/机位保持比例、错人次数、可见全身保留率、镜头抖动、人工确认次数、完整端到端耗时与峰值内存。900/900 取景连续不能代替身份正确证据。

### 参考镜头对齐（2026-09-10）

- 用户提供 31.435 秒、720×1280、60 fps 的竖屏参考，要求 B 跟随达到类似效果。联系表观察到站立取景尺度稳定、下蹲保留舞台空间。
- 渲染增加 0.8 秒邻域中心/底线平均、3 秒邻域站立高度估计与 20% 头脚安全边距；快速横移时在可用留白内平滑中心，不再放大人物框。短于 0.5 秒的轨迹或几何异常保持上一可用机位，超时仍回退全景。跟踪身份阈值未放宽。
- 渲染测试 26 passed，analysis 全回归 338 passed，`git diff --check` 均退出 0；包含下蹲保持尺度、快速横移不放大取景、短暂丢失与异常几何保持测试。真实 30 秒 v5 预览 `.local-ai/fancam-previews/B-reference-framing-v5-30s.mp4` 生成退出 0，用时 85.11 秒；900/900 帧保持竖屏取景，620 帧来自当前可用观测，280 帧为有界插值/机位保持，全景回退 0 帧。逐秒联系表保持 B，但这仍不是独立标注的身份准确率。
- 当前 OpenVINO 0277 Re-ID 只有 129/180 采样点被跟踪器直接接受（71.7%，不是准确率）；官方模型范围偏站立全身且遮挡小于 50%，不足以宣称已满足舞蹈旋转、下蹲和长遮挡下的产品门禁。下一候选应以视频目标分割持续性 + 更强 Re-ID 重入 + WholeBody 头/脚验证为基准，而不是继续放宽 0277 阈值。

### 最新执行记录（2026-09-09）

- Stage 1 仍 In Progress；用户确认开头 B 的全身竖屏效果正确，要求持续保持同一人跟随。
- 2026-09-10 已生成可供人工验收的 30 秒连续预览：tracker 原始接受 129/180 样本（71.7%，不是身份准确率）；离线渲染用同一轨迹前后接受点桥接 275 帧，最终 900 帧中 896 帧保持 B 聚焦、4 帧为结尾不足 0.14 秒的全景回退。逐秒 30 帧联系表均为 B，遮挡期间保持目标区域但不能恢复源画面中被挡住的身体。
- 新预览为 ignored `.local-ai/fancam-previews/B-preview-20260910-30s-continuous.mp4`，H.264、540×960、30 fps、30 秒、无音轨（源无音轨）；仍标记 `preview_unvalidated`，等待用户观看，不代表全长视频或 Stage 1 已验收。
- 长间隔恢复不再仅依赖单帧高阈值：精确外观仍可立即恢复；较弱但相对其他四人明显领先的候选须连续三个几何一致观测才更新可信轨迹。10–12 秒错误候选未满足领先条件，14–28 秒抽查的恢复候选均为 B。
- 2026-09-10 新鲜验证：analysis 全回归 334 passed、`git diff --check` 退出 0；媒体探测确认 540×960、30 fps、30 秒。未提交、推送或部署。
- 核对已落盘的无特征短期尺寸一致性保护，并运行真实前 10 秒：60 样本，48 跟踪、12 回退，覆盖率 80%（同段旧版 39/60=65%，不是身份准确率）。300 输出帧中 231 聚焦、69 全景回退；运行 33.88 秒，退出 0。
- ignored 预览 `.local-ai/fancam-previews/B-preview-20260909.mp4`。逐秒联系表抽查约 8 秒恢复 B；遮挡与末尾仍回退，尚未达到连续稳定要求。源画面本身缺失的腿脚不能由裁切恢复。
- 新鲜验证：tracker 20 passed，analysis 全回归 331 passed，均退出 0。未提交、推送或部署。
- 后续：验证可靠背景运动补偿以处理连续推近，不盲目放宽身份重入阈值；仍保持未验证预览标记。

### 最新执行记录（2026-09-08）

- Stage 1 = In Progress。用户授权修复实际链路并优先预览 B（开场完整五人同框从左数第二位）；仍为 macOS 本机，未提交、推送或部署。
- 已加入连续运动/外观联合分配及 9:16 预览渲染。首次运行因渲染模块未就绪退出 1；补齐模块后重跑退出 0，用时 96.35 秒。
- 真实前 30 秒：180 个采样点，B 跟踪 39、回退 141（采样覆盖率 21.7%，不是身份准确率）；900 个输出帧中 186 聚焦、714 全景回退。输出 H.264、540×960、30 fps、30 秒，无音轨（源无音轨）。本机 ignored 产物为 `.local-ai/fancam-previews/B-preview-20260908.mp4`。
- 已抽查每 5 秒联系表：开场聚焦 B，其后抽查点多为全景，未达到稳定直拍预期。该产物仅为 `preview_unvalidated`，不能验收 Stage 1；下一步定位持续丢失和重入失败。
- 新跟踪/预览/渲染测试 31 passed，退出 0；音频合成测试的 FFmpeg duration 写法已从 `.5` 修正为 `0.5`。全 analysis 测试一次 321 passed，退出 0；评分证据修复后的回归另行复跑。
- 已修正复核输入字母到 member ID 的转换。旧评分的成员集合一致性不证明身份正确；新增默认关闭的身份验证证据门禁，人工确认成功也计入请求数量。不得以旧集合指标宣称身份准确率或选择成功。

