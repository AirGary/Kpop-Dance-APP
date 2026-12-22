# Known Issues

## 直拍 v3.7 放宽找回上限后的残留问题（2026-12-18）

- **混合框增多**：新增找回样本中 25/170 是“目标加另一人”的合框（C 87.4–88.5 秒在 A 身后最集中）。没有错人，但镜头中心偏到两人之间。根因：上限只按不重叠的其他人框测量。处理放在阶段 2。
- **A 39.6–39.7 秒**：A 的补接框实际是 D（A 几乎完全被挡），v3.6 起就有，五人互斥检查才暴露。约 0.2 秒，未修。
- **D 自己的补接错**：D 的补接有 8 个样本落在 B、C 身上，只影响将来的 D 直拍。补接帧仍不做跨成员排除。
- C 的上限 0.263 低于少量其他人框距离（0.15%），目前靠领先差 0.1 和连续 8 样本挡住。

## 直拍 v3.5 重新找回未经身份复核（2026-12-17，v3.6 已修复）

**2026-12-17 更新**：v3.6（2026-12-22 随 v3.7 本地提交）修复了下文的错人：补段框不再改选，找回排除其他成员占用的框，并加距离上限。独立验收 0 错人。剩余低级风险：D/E 无身份文件，无法排除；补接帧不做排除；补段位置检查实际不生效；尺寸合格但衣服不符的补段会记为遮挡，水平位置仍跟这个未核实的框。混合框（框里有两人）共 21 个样本，归入取景质量问题。以下为 v3.5 的原始记录。

v3.5 用 ReID 加衣服颜色在跟踪空档里重新找回目标，A/B/C 全景回退减少 19.0/28.2/9.3 秒，但找回片段未逐段核对。风险点：

- 每个成员独立找回，没有跨成员排他，同一个人可能同时被两名成员取景。
- 接受阈值是目标自身距离的第 90 百分位，没有绝对上限。
- 找回的框若尺寸异常，会改选离中心最近的其他框，且不再经 ReID 确认。A 的重新选框从 0 变为 9，原因未查。
- 抽查图显示 A 在 72.8、74.2 秒，C 在 124.5 秒的检测框包住两人，会把取景中心拉偏。

2026-12-17 已证实：full 模式检查出 5 个冲突，独立验收逐段核对确认 **A 在 71.37–72.37 秒有 9 个错人样本**（5 个在 C 身上，4 个在 E 身上；验收记录原写作 D，2026-12-18 按 r16 映射更正），全部来自找回帧被尺寸检查改选。另有 19 个“混合”样本（框套住两人）。B、C 无错人。v3.5 阶段 1 未通过，不作基线；`--reacquire` 默认关闭。详见 `docs/PROJECT_STATUS.md` 2026-12-17 节。

## 直拍取景质量待改进（2026-12-17）

以下来自 v3.4/v3.5 报告与抽查图，均为 Locally Observed，未修复：

- **全景回退占比高**：v3.5 的 A/B/C 分别为 24%、27%、40%。竖屏全景里人物很小，基本无法用于学舞。根因在 r16 身份跟踪丢失，取景层无法解决。
- **模糊上下边**：MAX_CROP_H 允许裁切高到源画面的 1.3 倍，超出部分用模糊画面补。三人裁切高度中位数约 1570–1606 px，高于 1440 px 的源画面。
- **尺度不够稳**：人物占画面 cv 为 0.15–0.20，C 的 p5 只有 0.31。蹲伏、背身时身高估计不准，回退前后的缩放也会拉低这项。
- **指标自测**：姿态每 6 帧采样一次，“手脚出画”只统计采样帧。抖动指标只衡量规划路径，不是观感；固定机位视频没有测到源镜头晃动的抑制。
- **主线未完成**：《Trophy》灰帽舞者 v3（手持镜头）尚未生成，v3.4/v3.5 只在练习室视频上验证。
- **性能**：179 秒视频姿态提取 835 秒、渲染 357 秒；衣服颜色、ReID、渲染各自完整解码一次视频。

## Trophy 灰帽舞者 v2 的主体大小与抖动待细化（2026-12-08）

用户认可 v2 的整体方向约 85%，并指出源视频变焦和晃动会让人物在固定裁切中的大小变化。当前 270×480 固定裁切跟随横向中心，但不补偿目标远近，也未稳定源镜头运动；手脚和伸展动作在某些时刻可能贴近或超出取景边缘。

下一步是独立细化取景中心与尺度平滑，不能把舞者自身蹲伏、伸展误判成远近变化。保留现有跟踪模型、阈值及身份判定。重点检查 8–9、43–46、54.5、113.5–114.25、139、150.5 和 160–162 秒。v3 尚未生成，现有 32 时刻抽查不代表全片逐帧验收。

## 五人集合并散开后跟拍未及时恢复（2026-11-25）

人工验收发现副歌中五人清楚可见时仍回到全景。首个长共同回退区间为 45.933–55.133 秒。冻结跟拍映射从 45.512 秒起全部为空，到 55.105 秒才恢复首位成员。46–55 秒的 90 个采样点每点都有 5–28 个检测候选，但没有分配给任何已知成员。原片抽帧看到队形集合、交叠后再次散开，约 53–54 秒已可辨认五人，跟拍仍未恢复。候选数量包含重复或低质量框，具体身份需逐帧核验。

优先检查集合前后的身份关联与重新接回。验收要求散开后五人的跟拍能接回对应编号，保留不确定画面的全景回退，并核对集合前后有无串人。另有共同回退区间，需分别核实原因。

## B 全片待验收（2026-11-25）

r16 技术回归已通过。仍有 15 段回退，合计 71.93 秒。渲染台账将这些段落记为跟踪缺失，具体画面原因待人工确认。验收时也需检查 36–37.43 秒的构图过渡。详见[回退台账](coordination/render.md)。

## 历史多模型短片对照门禁（2026-11-19）

2026-11-20 更新：用户已认可所示 27–36 秒右侧 r15 候选效果；下方“动态人工验收待完成”是先前状态。当前剩余门禁为全片回归与全片身份/构图验收；该认可不补齐历史逐帧真值、模型追溯或音轨证据。

- **状态：** 第 2 步未验收；固定版本代码及 r15 真实产物技术复核通过，动态人工验收待完成。当前蓝本为 `docs/DEVELOPMENT_BLUEPRINT.md`；下方较早问题保留其历史适用范围。
- **渲染对照：** 历史 r13/r14 漏传 `inferred_times`，原结果仍不作公平对照。修复后的 r15 四版已完成真实编码、完整解码及独立技术复核；回退减少 168 帧（5.6 秒）尚不能等同正确身份取景增益，需动态标注。
- **身份安全：** 1787 个采样、29 条有锚点匿名轨迹中有 12 条跨时间多身份锚点冲突。冲突与历史逐点证据一致，但不等于已经视觉裁定错人。固定片段的比较/渲染入口拒绝检查已通过独立复审；未证明全片或通用切镜安全，禁止据此直接推广全片。
- **执行阻塞历史：** 此前账户用量限制中断已在本轮恢复，三组均完成当前工作；无需将旧中断继续视为当前阻塞。当前缺口是动态人工验收。
- **证据边界：** 历史四组 JSON 的 332–335 点仍无机器可复现身份参考；蓝本记录的后续目视观察与此应分别报告。源片无音轨，音轨保留及同步未验证。历史 r13/r14 与 SAM receipt 的生成时版本追溯不完整。
- **证据入口：** `docs/coordination/tracking.md`、`render.md`、`review.md`；旧实验与 dirty 全部保留。未运行产品集成、全片回归或盲测。

## High-precision Fancam tracking fails the real five-member candidate baseline

- **Status:** blocked by measured local acceptance failure on 2026-08-18.
- **Impact:** the appearance-aware tracker does not hardcode a group size, but
  the supplied five-member practice source produced `8` durable top-level
  candidates in `88.99s` at the original CPU stride `30`, and again produced
  `8` candidates in `411.29s` with the approved accuracy-first candidate stride
  `6` and target stride `30`. A subsequent strict 3-second, high-confidence
  dormant-track Re-ID reconnect (`>=0.90`, lead `>=0.08`) was independently
  tested but the same acceptance still produced `8` candidates in `366.54s`;
  it therefore still
  presents fragmented/extra identities as dancers. The real chain correctly
  stopped before target selection, so selected-member continuity,
  low-confidence confirmation frequency, WholeBody landmark coverage and
  Fancam crop coverage are unverified.
- **Next:** diagnose the extra durable-cluster evidence using only transient
  local job artifacts. Neither denser sampling nor strict short-gap reconnect
  resolved the split, so identify the remaining tracking/association boundary
  before changing production logic; then add a failing regression that distinguishes the five
  members from fragments/background people without a production group-size
  constant, and rerun the same private acceptance test. Do not retain the
  source video, result package, embeddings, frames or screenshots in Git.

## Re-ID Task 4 CPU sampling baseline

- **Status:** resolved for the documented local acceptance path on 2026-08-14.
- **Impact:** the default stride 6 makes CPU target-pose analysis of the 180
  second local acceptance video exceed the smoke polling window; it must not be
  used as a bounded acceptance configuration.
- **Resolution:** use the existing local Demo baseline
  `LOCAL_AI_FRAME_STRIDE=30`. The real smoke reached `resultReady` in 155.07s
  with the required identity, confirmation, coverage, and v1-package checks.
- **Risk:** stride 30 is a local Demo sampling trade-off, not evidence of
  full-30fps pose fidelity. A product-quality performance/precision baseline
  remains future work.

## Manual Simulator visual confirmation is blocked by real app-path input

- **Status:** observed on 2026-08-14; the prescribed iPhone 17 Pro Max iOS
  26.5 Simulator run cannot reach the confirmation UI with its actual managed
  upload. This was corrected in the Worker on 2026-08-17 and requires a fresh
  managed upload for Simulator confirmation.
- **Root cause:** the local app imported the ignored real video from Photos,
  produced the managed compressed upload, and received 8 displayed candidate
  clusters. The persisted Worker output contained 124 fragments, while the
  selected longest cluster had only fragment 17 (11–74 seconds). Although the
  clustering output contained 99 `awaiting_confirmation` boundaries, all were
  directed toward the selected fragment. The checkpoint scheduler only looked
  forward from an accepted fragment, so it silently skipped the reverse
  boundaries and produced a partial result.
- **Resolution:** selected fragments now also inspect reverse ambiguous
  boundaries and pause for the same private-image confirmation before any pose
  checkpoint is produced. The regression is covered by the Worker confirmation
  test suite. This preserves the conservative rule: no ambiguous predecessor
  is added to a member Fancam without a user decision.
- **Impact:** the existing direct-source automated smoke does not establish
  that the real iOS managed-upload path has an ambiguous identity boundary.
  Consequently this run cannot visually confirm private crops, `same` tracking
  resumption, or `different` complete-frame fallback. Fixture UI tests and
  scripted API decisions remain distinct, non-substituting evidence.
- **Next:** run a fresh Simulator upload and validate the real confirmation
  sequence plus the member-Fancam view. Do not manufacture a confirmation in
  the runtime and present it as natural Worker behavior.

## Simulator analysis view can retain an obsolete 5% state

- **Status:** resolved in the local working tree on 2026-08-17; a fresh
  simulator import remains required for manual end-to-end confirmation.
- **Root cause:** the developer-only Jobs API diagnostic action created a
  metadata Job and overwrote `DanceProject.remoteJobId`. SwiftUI then cancelled
  the real polling task while retaining its already-rendered `detecting` state,
  even though the Worker job had reached `awaitingTarget`.
- **Resolution:** `AnalysisConnectionModel` now treats the diagnostic Job as
  transient connection state and never writes it to the project's real
  analysis identity. The explicit regression test preserves an existing active
  Job ID after a diagnostic request.
- **Verification:** `AnalysisConnectionModelTests` passed 2/2 on iPhone 17
  Pro Max (iOS 26.5); the local FastAPI health endpoint was reachable. The App
  was reinstalled after clearing only its sandbox, so its old persisted Jobs
  cannot be displayed as a fresh run.
- **Next:** import the source video again and confirm the status progresses
  from candidate detection to dancer selection rather than remaining at 5%.

## Single-sample identity fragment caused target analysis to fail

- **Status:** resolved in the local working tree on 2026-08-17; a fresh
  Simulator upload is required because the failed temporary Job cannot be
  retroactively resumed by the currently running local server process.
- **Root cause:** the real upload created an otherwise valid one-sample
  fragment at 54 seconds. Its serialized start and end were equal, while the
  confirmation API correctly requires a strictly positive interval. Building
  the protected identity confirmation therefore raised
  `identity fragment interval is invalid`, surfaced generically as
  `analysis_runner_failed`.
- **Resolution:** a one-sample fragment is now represented as the minimum
  valid 1 ms confirmation interval; malformed reverse intervals remain
  rejected. The coordinator also safely requeues an identical target request
  after `failedRecoverable`, rather than making a previous Worker fault
  permanent.
- **Verification:** the exact failed Job's persisted plan now constructs the
  expected confirmation (`54.000–54.001s`) without error. Worker gate: `110
  passed`; backend gate: `232 passed, 1 skipped` (one existing
  Starlette/httpx deprecation warning).

## iOS identity confirmation decoder drift

- **Status:** resolved in the local working tree on 2026-08-17; awaiting
  manual Simulator confirmation.
- **Root cause:** the iOS DTO required a `kind` property that is neither part
  of the backend `IdentityConfirmationResponse` schema nor used by the
  application. A valid `awaitingConfirmation` response was therefore mapped
  to the generic “后端响应无法识别” error.
- **Resolution:** removed the obsolete required DTO property and changed the
  networking regression fixture to the server's actual response contract.
- **Verification:** `AnalysisAPIClientTests` passed 6/6 on iPhone 17 Pro Max
  (iOS 26.5). The local FastAPI health endpoint was reachable and the updated
  app was installed with its current local-AI configuration. The user still
  needs to confirm the visual identity-decision screen.

## 历史：macOS 桌面 Fancam 实验记录

2026-08 至 2026-10 的桌面 Fancam 实验问题已于 2026-12-22 移到 [archive/KNOWN_ISSUES-desktop-fancam-2026-08-10.md](archive/KNOWN_ISSUES-desktop-fancam-2026-08-10.md)。
