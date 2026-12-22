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

- **状态：** 第 2 步未验收；固定版本代码及 r15 真实产物技术复核通过，动态人工验收待完成。当前蓝本为 `DEVELOPMENT_BLUEPRINT.md`；下方较早问题保留其历史适用范围。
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

## 历史：macOS 桌面 Fancam 实验记录（2026-08 至 2026-10，原 `codex/fancam-development-snapshot` 分支）

> 2026-12-09 T0 合流时从快照分支并入，仅作历史，当前状态以上文和 `DEVELOPMENT_BLUEPRINT.md` 为准。

本桌面分支的 Fancam 限制见下方新增章节；其余内容为基线历史。本次不发布或验证 iOS/API/云端修复。

### Desktop camera stabilization remains awaiting visual acceptance (2026-10-20)

- r8 eliminates all 230 geometry-only fallback frames on the same fused input;
  2533/5360 frames (47.26%) still fall back because the B trajectory is missing.
  Identity observations/inferences remain 656/215; coverage is not accuracy.
  83/84/86s now retain local B framing; 67.5/115/160/165/170s gaps remain.
  Motion metrics improve, but contact sheets cannot establish dynamic viewing
  acceptance. Body containment overrides motion limits on abrupt movement.
  Foreground occluders and body pixels absent from the source are not repaired.
  Default bridge behavior and identity gates are unchanged; this is an offline
  desktop experiment, not an accepted product release.

### Offline member trajectories remain unaccepted (2026-10-06)

- 2026-10-11 overlap/adjacent-continuity association candidate restores B
  inference from 5 to 72 samples in a fixed 78–92s real replay; all six
  reviewed 83–88s B controls match their correct boxes. This is local evidence,
  not measured full-source identity accuracy. Full r7 completed with exit 0;
  verified 2026-10-15: inferred B 148→215, no lost/changed old B samples,
  fallback 2878→2763/5360 (51.55%); all frames decode, exit 0.
  All 67 added sample boxes and 15 matched rendered frames were inspected.
  85/87/88/89s improve, but 83s changes from close to wide; 84/86s still
  fall back. 67.5/160/165/170s gaps remain. Foreground occluders and source
  truncation remain visible; no full-source identity/full-body acceptance.
  Adjacent-frame priority can suppress stale-endpoint recovery;
  retain reciprocal links, ambiguity rejection and agreeing endpoint anchors.

- r6 full-length validation completed on 2026-10-11: exit 0, 1721.39s wall
  time; all 5360 frames decode (exit 0). Identity observations remain 656,
  inferred samples fall from 161 to 148, and wide fallback rises from 2850
  to 2878/5360 (53.69%, +28 frames). Matched five-second contact sheets show
  67.5s regressing from close to wide; 85/88/160/165/170s remain wide.
  Local camera-estimation correctness does not establish global improvement.
  The desktop branch is an experiment, not a visually accepted release.
  Sparse samples do not measure identity accuracy or full-body retention.

- Camera compensation now requires masked-background alignment improvement
  (2026-10-11). Fixed-observation/anchor real replay joins the reviewed B paths
  at 85–88s into 84.301–88.905s and rejects the .17457 false translation.
  This is a local geometry improvement, not successful identity recovery:
  inferred B samples remain 5, all six controls still lack recovered identity,
  and overall reciprocal links change from 623 to 612. Subsequent full-length
  rendering regresses coverage as recorded above; identity accuracy remains
  unmeasured. Translation-only
  photometric validation can fail on illumination changes, repeated textures,
  zoom/rotation, or insufficient unmasked background. Keep Stage unaccepted.

- 2026-10-11 current-configuration diagnostic (opening to 92.1s, exit 0)
  confirms six reviewed B detections at 83–88s are present (IoU 1 against
  prior reviewed boxes, confidence .56–.86). All six fail the existing .03
  crop-quality gate (.00536–.02717), so identity features are unavailable.
  Reciprocal paths split at 83.9/84.0 and 86.5/86.6s; the latter boundary's
  estimated camera translation is .17457 while uncorrected box-center motion
  is .03665. Edge clamping allows the forward gate (.05937 <= .06) but the
  reverse gate fails (.17617 > .06). This splits the reciprocal graph;
  surviving paths have a B anchor only before 82.716s or no anchors at all.
  Whole-frame phase correlation is not validated background motion. First
  validate camera estimate reliability; do not lower identity gates to label
  these anonymous paths. Evidence: ignored B-paths-20261011 report files.

- Earlier enhanced r5 full run is finished, exit 0 (1694.01s), and decode
  checked on 2026-10-11, exit 0. It recovers 161 inferred samples beyond
  656 identity observations, but still has 2850/5360 wide frames (53.17%).
  Keyframes at 85/88/160/165/170 seconds remain wide. Four enhancements
  have synthetic coverage (434 analysis tests passed); visual acceptance
  is still unmet. Camera compensation estimates translation only; visibility
  labels are heuristics, not measured occlusion truth. Do not tune thresholds
  again without segment-level evidence of broken paths or missing anchors.

- Full-length run exits 0 and fully decodes, but falls back on 2927/5360
  frames (54.61%). Only 81 samples are recovered beyond 656 direct observations.
  Keyframes at 85/88/165/170 seconds still show wide framing; at 160 seconds
  the occluded crop includes a foreground member. This does not meet the user's
  continuous-close-framing reference. Do not rerun the finished job unchanged;
  diagnose visible-member trajectory breaks and missing anchors next.
- The opt-in reciprocal trajectory layer and absence hold policy pass 421
  analysis tests and a scoped read-only review. A 30-second real run encodes and
  fully decodes successfully, but retains 174/900 fallback frames; ten sampled
  frames do not establish identity accuracy. Full-length validation is finished.
  Detection continuity plus agreeing endpoint anchors is a heuristic;
  ambiguous crossings, missing anchors and long detection gaps remain unknown.
  This is not a globally optimal multi-hypothesis solver or measured identity
  accuracy. Inferred observations never update identity galleries or reseed masks.
- A sandboxed real run repeatedly reports OpenVINO `Xbyak err=11`; the embedder
  converts these inference failures into missing features. That run was stopped
  and retained as a failure; the local CPU 30-second rerun outside that restriction
  succeeded. The full-length rerun is finished. A valid encode alone will
  not close the full-length second-row issue.

### EdgeTAM fusion remains experimental (2026-09-11)

- State-separation/reseed full-source experiment regresses continuity: 403/1787
  trusted samples, 39 reseeds, 2845/5360 fallback frames (53.08%) versus 2080
  previously. All frames decode, but second-row recovery remains unproven.
  Diagnose assignment vs overlap/appearance/confirmation rejection before
  relaxing gates; more nonempty masks do not establish correct identity.

- r4 rendered full-source output completes successfully (1689.74s, decode
  exit 0), but remains unaccepted: 2080/5360 fallback frames (38.81%), versus
  1963 before; 2243 observed and 1037 bridged/inferred focused frames. Local
  identity corrections do not establish overall continuous-lock success.
  Stop further threshold patches after this third attempt; review identity
  state isolation and mask re-prompting before another structural change.

- 2026-09-15 r4 gallery-learning guard improves the r3 regression but is not
  accepted: same-frame full-source comparison exits 0 in 663.23s; 899/1787
  accepted vs old baseline 1056/1787 (not accuracy). On 70–92s all 220 sample
  geometries match baseline, restoring the earlier continuity loss. Visual
  125–145s five-second samples select B instead of the old wrong member.
  Missing tracks remain elsewhere; full rendered verification is in progress.

- r3 distinctive-competitor veto has a coverage regression: full same-input
  run exited 0 in 637.18s, accepted 669/1787 vs baseline 1056/1787. Visual
  samples around 125–145s show some corrected B selections, but correct
  baseline tracks around 75–90s are absent in the new path. Do not promote
  or render this as a successful overall upgrade without resolving lost tracks.

- 2026-09-13 full-source same-frame ablation of the new competing-appearance
  veto produced identical selected boxes on all 1787 samples (1056 accepted
  in both runs, exit 0, 641.93s). It fixes a synthetic contract violation but
  does not improve this source. Five-second overlays show wrong-member identity
  boxes around 125s onward; investigate the first association/template drift
  before claiming a rendering or mask-only solution.

- Full-length B experiment finished (exit 0, 1637.43s wall time): 1963/5360
  output frames fall back (36.6%). Ten-second visual spot checks show other
  members centered and B off-center/outside the crop in later sections.
  A successful encode does not mean continuous correct identity; this output
  is for viewing current behavior only and fails Stage acceptance.

- Bounded mask-camera continuity is opt-in and not an acceptance fix. Real
  30s run on 2026-09-12 exited 0 in 294.33s but added only 3 inferred samples;
  24/900 output frames still fall back. Whole-video decode passed. The mask
  predictor is still prompted only at the opening frame: investigate reliable
  identity-reacquisition re-prompting before relaxing continuity gates. Frame
  coverage includes inference and does not establish identity accuracy.

- 2026-09-12: corrected 30s MP4 exists and all 900 frames decode successfully,
  but the original process summary/exit code was lost with its session. Visual
  spot checks still show foreground occlusion near 6s and full-stage at 29s.
  A fresh 10fps trace (exit 0) accepts B through 28.712s then rejects the tail:
  nearby detections mostly lack embeddings; one 0.767 similarity candidate
  fails the short-gap 0.8 gate. Identity-missing fusion discards mask evidence,
  and a trailing gap lacks the right endpoint needed for bounded interpolation.
  Do not resolve this by labeling propagated masks as confirmed identity or by
  weakening appearance thresholds without controlled occlusion counterexamples.

- Same-input 30s/10fps ablation isolated a template-quality contract bug:
  1194/1194 valid descriptors were below the newly introduced 0.5 focus-score
  gate (embedder validity threshold is 0.03, not a probability threshold).
  Guarded trackers accepted 62/300 samples vs 156/300 without the gate.
  The tracker now shares the embedder threshold and retains overlap protection.
  Strict reentry also preserves the strong-appearance eligibility branch while
  requiring three observations. Regression: 357 passed; video accuracy remains
  unmeasured and the corrected pipeline still requires rendered validation.
  Corrected same-input run: unguarded 156/300, strict-only 156/300,
  guard-only 197/300, guard+strict 182/300, 116.66s, exit 0.
  These are accepted tracking samples, not rendered frames or identity accuracy.

- MPS produced invalid masks even with the official frame loader; exact failing
  operator is not isolated. CPU is the experimental CLI default, not a proven
  performance solution.
- CPU mask-only 30s: 106/900 fallback frames. Detector/Re-ID geometry fusion:
  33/900 fallback frames, 100/150 accepted identity samples, 150.16s end-to-end.
  The ending still loses B; v5 remains the continuity baseline. Geometry
  acceptance and nonempty masks do not establish identity accuracy.
- Source checks at 9–14s show feet outside the original frame, so full-body
  retention cannot be measured there as though the feet were available.
- Gallery protection, optional strict three-frame reentry and WholeBody bounds
  are now implemented with tests. CPU 10fps/30s integration completed in
  280.27s, exit 0: 166/300 identity/pose samples, 294 nonempty masks,
  720/900 focused frames and 180 fallback frames. This regresses continuity
  versus the previous 33 fallback frames and is not an accepted upgrade.
  Initial-overlap/reentry contamination guards added after this run are tested
  but not included in its real-video evidence.
- Interleaved MMPose/RTMDet initially failed because pose initialization changed
  the global registry scope; scoped pose execution restores the detector scope.
  Regression reproduced before the fix and the subsequent real run completed.
- Pending: same-frame ablation of sampling/template protection/reentry before
  changing thresholds; full confirmation state machine and mask re-prompting;
  full-video identity/framing validation and peak-memory measurement.

### AI proposal acceptance remains distinct from component selection

- **Status:** active Stage 1 acceptance boundary; all 30 review scenes were explicitly accepted, and the resulting legacy truth was recoverably migrated on 2026-09-04 to exactly five stable anonymous member IDs with no within-scene duplicates.
- **Impact:** AI-generated anonymous proposal scenes are only a local ignored draft until explicitly accepted. `high` scenes may be batch-accepted, but every `review` timestamp requires explicit local acceptance; no unaccepted scene can become truth. Automated confidence must not be represented as a member identity decision or as evidence that the component-selection gate passed.
- **Next:** retain the migrated canonical truth and its ignored legacy backup. `no_safe_candidate` remains until a user-authorized aggregate evaluation against that human-accepted truth passes.

### Stage 1 component selection awaits a real aggregate evaluation

- **Status:** intentionally blocked at `no_safe_candidate`; same-run local review runner/CLI is synthetically verified on 2026-08-24, but no real source evaluation has run.
- **Impact:** the current RTMDet-m + OpenVINO 0277 + existing tracker baseline
  has hash-gated Apache-2.0 provenance and a passing local CPU probe. Local
  anonymous truth exists only in the ignored local boundary, and its real-source
  aggregate score has not been produced. Detection/embedding counts alone cannot
  establish identity accuracy, false locks, ID switches, or confirmation
  frequency, so the baseline must not be selected.
- **Next:** only after explicit user authorization, run the baseline against the
  local truth to obtain aggregate metrics, and retain `no_safe_candidate` if any
  safety threshold fails. Do not install a replacement component merely to
  advance this stage.

### Task 3 real aggregate evaluation has not run

- **Status:** same-run local review runner/CLI implementation and synthetic verification completed on 2026-08-24; no real source score has been run.
- **Impact:** the registered current baseline now has a truth-consuming direct-source
  runner and aggregate-only CLI, but no detection, identity, switch, false-lock or
  confirmation metric may be claimed until a user-authorized local run completes.
  Selection remains `no_safe_candidate`.
- **Next:** retain the existing privacy boundary and run only after explicit user
  authorization; stdout, scorecards and Git must continue to exclude frames, boxes,
  embeddings, labels and source paths.

### Current aggregate runner remains unproven on a real source

- **Status:** same-run local human review is synthetically verified on 2026-08-24. The confirmed cancellation/rejection review findings are covered: Esc cancels the run with nonzero CLI exit and no stdout, while reject remains an unconfirmed safe result. A user-authorized private aggregate run remains pending.
- **Impact:** the CLI does not accept pre-run runtime-ID mappings: it creates a per-run in-memory reviewer, while its stdout remains aggregate-only. This does not establish a real component-selection result, so it must not unlock rendering or change `no_safe_candidate`.
- **Next:** only after user authorization may a private local run be used to produce an aggregate score; retain `no_safe_candidate` unless that score passes.

### High-precision Fancam tracking fails the real five-member candidate baseline

- **Status:** mitigated for a source-specific 30-second preview on 2026-09-10,
  but not resolved for full-video Stage 1 acceptance. The older candidate path
  fragmented five dancers into eight identities; the new preview path fixes the
  configured group at five and initializes A–E left-to-right from the opening
  complete scene.
- **Impact:** B is accepted by the tracker on 129/180 samples in the first 30
  seconds. Bounded interpolation and a maximum 0.5-second camera hold now keep
  the 9:16 v5 preview framed for 900/900 output frames (620 observed and 280
  inferred/held). A 30-frame contact sheet was visually checked and stayed on B,
  but this is local preview evidence, not independently labelled identity
  accuracy. The current 0277 appearance model is documented for mostly upright
  full-body people with less than 50% occlusion, which does not cover this
  video's turning, crouching and heavy overlap. Occluded body parts and body
  parts absent from the source cannot be restored by cropping.
- **Next:** obtain user playback acceptance of the 30-second preview, then run
  and inspect the full source before Stage 1 acceptance. Benchmark a target-mask
  video tracker plus stronger Re-ID and WholeBody head/ankle framing checks
  against the existing accepted truth; do not relax 0277 thresholds and call it
  accuracy. Keep `preview_unvalidated` and the identity-evidence selection gate
  closed until independent evidence is available. Do not commit source video,
  frames, crops, embeddings or rendered media.

