# 归档：docs/ROADMAP.md 2026-12-15 版（2026-12-22 移出）

只作历史查询。当前路线图见 [../ROADMAP.md](../ROADMAP.md)。


更新：2026-12-15（规划）；2026-12-11 第一算法基础；初版 2026-12-09。依据：`main`、PR #38 分支 `codex/multimodel-tracking-20261202`（含 `DEVELOPMENT_BLUEPRINT.md`）、快照分支 `codex/fancam-development-snapshot`，以及 2026-12-09 在 Linux 云容器的实测。本文是执行清单；产品要求与门禁仍以 `DEVELOPMENT_BLUEPRINT.md` 为准，冲突时以蓝本为准。

## 结论

1. **当前阶段 = 阶段 1「macOS 单人直拍 Demo」，未验收。** 最接近成品的是《82MAJOR Trophy》灰帽舞者 v2（用户评价 85%），但它是 **194 个人工锚点引导的固定裁切**，不是自动跟踪结果。自动链路在五人练习视频上仍有 15 段、共 71.93 秒回退到全景。
2. **两条主线并行，互不阻塞：** A = 取景质量（v3：主体尺寸稳定、去抖、不切四肢）；B = 自动身份（集合散开后找回同一人，45.9–55.1 秒全员丢失是代表案例）。A 决定“像不像直拍”，B 决定“能不能不靠人工”。
3. **最大工程障碍不是算法，是可复现性。** 原先代码分散在 3 个分支 + Gary 的 Mac 本地目录。T0（2026-12-09）已把 PR #38 与快照分支合入本分支、去掉可改的写死路径；v2 渲染脚本已补入 `scripts/trophy/`，锚点存项目文件。
4. **云端（本容器）能做：** 单元测试、纯逻辑/几何/渲染参数开发、代码审查。**不能做：** 真实推理（模型下载域名被网络策略拒绝）、任何用真实视频的验收（源视频只在 Mac）。真实运行和人工观看必须在 Mac。

## 当前计划（2026-12-15）

**结论：** A 线（取景）已达第一算法基础，暂不再加功能。主攻改为 B 线（身份跟踪）：在算法上，v3.5 的重识别找回已把副歌段的全景回退减少 15–37%，但代码还只在 Gary 的 Mac 上，没有提交。下一步依次是：确认 v3.5 并入库 → 补齐五人 → 攻 C 这类衣服相似的成员 → 换视频盲测。

### 任务状态

| ID | 状态 | 证据 / 说明 |
|---|---|---|
| T0 | ✅ 完成 | PR #39 已合入 main |
| A1–A2 | ✅ 完成，属于第一算法基础 | `render_v3.py` v3.4；标签 `snapshot-20261211-01-fancam-v3.4-algorithm-baseline` |
| A3 | 等 Gary 评分 | Trophy v3.2 已在 Mac 出片（尺寸波动 0.29→0.16，带模糊补边） |
| B1 | ✅ 定性完成 | 副歌段交叉密集，r16 没给出身份；双向 IoU 补接接不上。还没有逐点分类统计 |
| B2 | 进行中：v3.5 `--reacquire` | 用 OpenVINO 0277 重识别加衣服直方图，三个条件同时满足才接回：相似度 ≥ 跟踪器确认帧的 p90、明显高于第二像的人、连续 8 个采样一致。默认关闭；不加开关时与 v3.4 逐项一致 |
| B3 | 部分：A、B、C 完成，D、E 未做 | 见下表 |
| C1 / C2 / D | 未开始 | 依赖 B3 |

### 五人片成绩（`videoplayback.mp4`，Mac 本地验证，不是最终验收）

| 成员 | r16 全景 | v3.4 全景 | v3.5 全景 | 四肢出画帧（v3.5） | 错人抽查 |
|---|---|---|---|---|---|
| A 白外套、棕短裤 | 72.7 s | 62.5 s | **43.5 s** | 2 | 找回的 6 段都是 A |
| B 深蓝短裙、灰背心 | 71.93 s（旧口径） | 75.7 s | **47.5 s** | 0 | 11 段中 92.1–93.0 s、167.5 s 待 Gary 确认 |
| C 牛仔外套、白短裙 | — | 81.0 s | **71.7 s** | 0 | 找回的 4 段都是 C；另发现 r16 在 72.8–73.3 s 跟错了人 |

B 的 r16 71.93 s 和 v3.4 的 75.7 s 统计口径可能不同（v3.4 把缓入缓出也算进去了），还没核实。

### 接下来按顺序做

| # | 任务 | 验收标准 | 地点 |
|---|---|---|---|
| 1 | Gary 看 B 的 92–93 s、167.5 s | 确认是 B → v3.5 入库，打标签 `snapshot-YYYYMMDD-NN-fancam-v3.5-reacquire`；如果错了 → 收紧条件后重跑 B | Gary，Mac |
| 2 | v3.5 代码入库 + 单测 | `--reacquire` 的判定逻辑有单元测试（含“第二像的人太接近就不接”）；`verify-fancam.sh` 全过 | Mac 提交，云端审查 |
| 3 | 统一全景秒数的统计口径 | 报告分开列出“无身份”和“缓入缓出过渡”两项；用 r16 和 v3.x 同一口径重算 B | 云端写，Mac 跑 |
| 4 | D、E 两人跑 v3.5 | 每人：完整解码；找回段 > 1 s 的每段截 3 帧核对；零错人 | Mac |
| 5 | 五人联合分配 | 每帧把检测框同时分给五人，不许两人共用一个框；C 的全景比 v3.5 再少，零新增错人 | 云端写，Mac 跑 |
| 6 | B1 逐点分类 | 剩余全景按“检测缺失 / 关联断开 / 外观区分不足 / 判定拒绝”列秒数，决定是否换检测器或加大检测分辨率 | Mac 出数据，云端分析 |
| 7 | 第二段视频 | 用一段没调过参数的多人视频跑 v3.5，报告回退和错人情况（进入 C2 之前的小盲测） | Mac |

### 本机文件

- 成片、姿态 JSON 和报告放在 `~/Documents/kpop翻跳/fancam-tests/`，不入库。这个文件夹在 git 里显示为未跟踪，将改为写进 `.git/info/exclude`。
- 等 Gary 确认后再清理：删 v3.3 成片、临时帧和 r16 副本，保留 v3.4、v3.5、对比片、核对图、姿态数据和报告。

## 当前进度

| 模块 | 状态 | 证据 / 位置 |
|---|---|---|
| iOS App（导入、上传、候选选人、练习播放器、9:16 跟随、身份确认页） | 已完成，Stage 6 时期 | `main`：`kpop/`；进阶段 2 前冻结 |
| FastAPI + 本地 Worker（RTMDet-m / ByteTrack / RTMPose / 结果包 v1） | 已完成 | `main`：`backend/`；本次实测 233 通过 1 跳过 |
| GCP 基础（Cloud Run、Firestore、Storage、Auth） | 已部署，闲置 | `infra/`；预算 JPY 1,000/月 |
| `fancam_demo` 离线直拍包（离线轨迹、身份融合、EdgeTAM 蒙版、预览渲染、真值、评估） | T0 已合入本分支（待合 `main`） | `backend/workers/analysis/stage_lab_analysis/fancam_demo/`；477 通过 1 跳过 |
| 多模型实验（C-BIoU、SAM 2.1 补缺口、人脸辅助重接、全片回归） | T0 已合入本分支，仍属实验 | `scripts/`、`tests/multimodel_*`；本地数据路径见 `tests/local_paths.py` |
| T0 代码合流 | ✅ 完成 2026-12-09：Mac 复核 verify-fancam 全过（478 + 30 + 6 + 3），check_render_prefix 与 check_r16 均 PASS | PR #39 |
| 五人练习片 B 成员 r16 全片 | 技术回归通过；用户观感 75% | 178.67 秒，回退 15 段共 71.93 秒 |
| 其余 4 人全片 | 已生成，未人工验收 | Mac 本地 |
| Trophy 灰帽 v2 | 用户 85%，阶段性认可 | 人工锚点引导，Mac 本地 |
| Trophy 灰帽 v3 | v3.2 已出片（尺寸 cv 0.29→0.16，模糊补边）；待 Gary 评分 | `scripts/trophy/render_v3.py`；Mac `~/Desktop` |
| **v3.5 重识别找回（2026-12-14）** | Mac 本地、未提交；全景：A 62.5→43.5、B 75.7→47.5、C 81.0→71.7 秒 | 见“当前计划” |
| **第一算法基础（2026-12-11）** | ✅ 取景 v3.4 + 空档补接；成员 A 全景 72.7→62.5 秒、四肢出画 3 帧、抽查无错人；Gary：“非常大的改善” | 标签 `snapshot-20261211-01-fancam-v3.4-algorithm-baseline`；`docs/PROJECT_STATUS.md` |
| 12 条视频盲测 | 未开始，素材未备 | 蓝本验收表 |
| 阶段 2 iOS 适配 | 未开始，依赖阶段 1 | — |

## 系统组件

```text
源视频(Mac 本地) → FFprobe 门禁 → 人物检测 RTMDet-m → 多目标跟踪 ByteTrack 风格 / C-BIoU
 → 身份证据：全身 Re-ID(OpenVINO 0277) + WholeBody 姿态(RTMPose-m 133 点) + 蒙版传播(SAM 2.1 / EdgeTAM) + 人脸(实验, 默认关)
 → 身份决策：锚点约束、排他分配、0.06 歧义差 + 三次连续确认、不确定即回退全景
 → 取景：9:16 裁切中心 + 尺度 + 平滑（v3 重点）→ FFmpeg 渲染、保留原音轨 → 人工观看
```

| 层 | 组件 | 代码位置 | 状态 / 风险 |
|---|---|---|---|
| 检测 | RTMDet-m person | `main` `detection.py` | 稳定；人群重叠处候选多且杂 |
| 短时跟踪 | ByteTrack 风格 + 镜头平移补偿 | `main` `tracking.py`；快照 `continuous_tracker.py` | 交叉后碎片化（五人片出 8 个候选） |
| 离线轨迹 | 双向匿名轨迹 + 两端锚点补路径 | 快照 `offline_tracker.py`、`global_clustering.py` | 12 条匿名轨迹跨时间多身份冲突，未裁决 |
| 候选关联 | C-BIoU 回放 | PR #38 `scripts/replay-cbiou.py` | 局部缺口 60/60 找回；未全片推广 |
| 蒙版补缺口 | SAM 2.1 / EdgeTAM | PR #38 `replay-sam-gap.py`；快照 `edgetam_preview_cli.py` | Mac MPS 可跑；与 C-BIoU 组合无额外收益 |
| 全身 Re-ID | OpenVINO person-reidentification-retail-0277 | `main` `reid.py` | Apache-2.0；特征区分力不足是已知限制 |
| 姿态 | RTMPose-m COCO-WholeBody | `main` `pose.py` | 用于头脚边界和动作保留 |
| 人脸辅助 | 本地人脸匹配（仅内存） | PR #38 `local_face_reconnect.py` | 默认关；首轮 44–56 秒新增 0 点，未达门槛 |
| 取景渲染 | 9:16 视口、回退拉远 | 快照 `preview_render.py`；PR #38 `run_full_regression.py`、`preview_b_pullback.py` | v2 固定尺寸，不补偿远近 |
| v2 锚点渲染 | 194 锚点 + 270×480 裁切 | `scripts/trophy/render-manual-solo-v1.py` | 只做横向移动；源仅 480 高 |
| 评估 / 真值 | 真值格式、评估 runner、验收 CLI | 快照 `truth*.py`、`evaluate.py`、`acceptance_cli.py` | 30–50 场景真值未标注 |

## 任务分解与验收标准

顺序：T0 → (A1→A2→A3) ∥ (B1→B2→B3) → C1 → C2 → D。A、B 两线只共享 T0 的代码基线。

| ID | 任务 | 依赖 | 交付 | 验收标准（全部满足才算完成） | 执行地点 |
|---|---|---|---|---|---|
| **T0** | 代码合流 + 去路径写死 | — | 一个开发分支 = `main` + 快照 `fancam_demo` + PR #38 脚本/文档；所有 `/Users/garysmac/...` 改为环境变量或 CLI 参数（如 `STAGE_LAB_SOURCE`、`STAGE_LAB_EXP_ROOT`）；补入 v2 渲染脚本与锚点格式说明（锚点数据本身不入库） | ① `pytest backend/workers/analysis/tests` 全通过；② `tests/multimodel_*` 在无 Mac 路径的机器上要么通过、要么明确 skip，0 个 FileNotFound；③ Mac 上用原命令复跑 r16 得到相同 133 项哈希；④ `main` 后端 233 项不退化 | 云端写代码，Mac 复核③ |
| **A1** | 目标尺度估计 | T0 | 每帧目标显示尺度序列 | 用可见人体高度（头→踝）估计；蹲伏、伸手、抬腿不触发放大（在 139、150.5 秒片段人工确认）；输出可视化曲线 | 云端写，Mac 跑 |
| **A2** | 中心 + 尺度平滑、源镜头去抖 | A1 | v3 渲染参数与代码 | 人物画面高度变化系数（全片）明显低于 v2，并写入报告；无可见抽动；8–9、43–46、54.5、113.5–114.25、139、150.5、160–162 秒逐段过 | 云端写，Mac 跑 |
| **A3** | Trophy 灰帽 v3 成片 | A2 | `Trophy-gray-cap-solo-v3.mp4` + receipt | 全片解码通过；原 AAC 音轨保留且同步；头脚在可见帧不被切；**Gary 观看评分高于 v2 的 85%** | Mac |
| **B1** | 集合散开失败的根因 | T0 | 诊断报告 | 对 45.933–55.133 秒逐采样点分类：检测缺失 / 关联失败 / Re-ID 区分力不足 / 锚点冲突拒绝；每类给帧数 | Mac 产出数据，云端分析 |
| **B2** | 散开后身份接回 | B1 | 默认关的实验开关 + 回归测试 | 五人片 53–55 秒内接回正确编号；**零新增错人**；44–56 秒既有 71 个分配全部保留；不确定仍回退 | 云端写，Mac 跑 |
| **B3** | 五人全片回归 | B2 | 五人各一支全片 | 每人：无未解释丢失/换框、无重复占用；回退秒数逐段列原因；B 回退总时长低于 71.93 秒 | Mac |
| **C1** | Trophy 自动化 | A3, B3 | 只给首帧点选、不给人工锚点的 Trophy 灰帽成片 | 与 v3 同等观感；正确跟拍 ≥ 95% 可取景时长；零错人 | Mac |
| **C2** | 盲测 | C1 | 12 条以上未调参视频的报告 | 蓝本验收表全项：零可见错人、覆盖 ≥ 95%、回退原因、耗时与峰值内存 | Mac |
| **D** | 阶段 2：iOS 适配 | C2 + Gary 决定平台 | 导入→点选→预览→导出 | 另立规格；不重新选模型 | 待定 |

统一规则（沿用蓝本）：身份正确优先于覆盖率；错人即回到对应环节；连续三次有效修复失败就暂停并报告；用户百分比评价是观感，不等于验收；用过的盲测素材调参后需补新素材。

## 开发环境

| 项目 | Mac（Gary 本机，唯一能跑真实推理） | Linux 云容器（2026-12-09 实测） |
|---|---|---|
| Python | 3.11（`.local-ai/venv`）+ 3.13（后端） | 3.11.x、3.13 均有 |
| 后端门禁 | `./scripts/verify-backend.sh` | ✅ 233 passed, 1 skipped |
| Worker + fancam + multimodel 单测 | `./scripts/verify-fancam.sh` | ✅ 477 passed 1 skipped；tracking 30 OK；acceptance 4 OK + 2 跳过；render 3 项跳过（缺 Mac 冻结数据）。仅需 `.[dev,fancam]` + opencv-headless，无需 torch |
| 推理依赖（torch、mmcv、mmdet、mmpose、openvino） | `scripts/bootstrap-local-ai.sh`，锁文件仅 macOS arm64 | 未装；模型域名 `download.openmmlab.com`、`storage.openvinotoolkit.org` 被网络策略拒绝 |
| EdgeTAM / SAM 2.1 | `.local-ai/EdgeTAM`（commit `7711e01`）+ `edgetam.pt`；SAM 依赖在实验根目录 | 不可用 |
| iOS | Xcode 26.6，iPhone 17 Pro Max iOS 26.5 Simulator | 不可用 |
| FFmpeg | 8.1.2 | 有 |

云端单测复现命令：

```bash
python3.11 -m venv /tmp/wv
/tmp/wv/bin/pip install -e 'backend/workers/analysis[dev,fancam]' opencv-python-headless==4.11.0.86
FANCAM_PYTHON=/tmp/wv/bin/python ./scripts/verify-fancam.sh
```

### 本地数据位置（T0 后）

实验脚本不再写死 `/Users/garysmac/...`，统一从 `tests/local_paths.py` 读取；默认值是 `~/` 下的原路径，所以 Mac 上不设变量即与原来完全一致。

| 环境变量 | 内容 |
|---|---|
| `STAGE_LAB_EXP_ROOT` | 冻结实验根目录（含 `new-baseline-20261104-run1/`、C-BIoU 回放） |
| `STAGE_LAB_RENDER_R15` | r15/r16 渲染产物目录 |
| `STAGE_LAB_FACE_GAP_DIR` | 人脸辅助 53–55 秒局部补丁目录 |
| `STAGE_LAB_FIVE_MEMBER_SOURCE` | 五人练习片 `videoplayback.mp4` |

例外（为保留冻结哈希，按字节保持原样）：`tests/multimodel_render/test_inferred_times.py`（被 `check_render_prefix.py` 钉住）和 `tests/multimodel_render/run_full_regression.py`（被 r16 `runnerSha256` 钉住）。前者由 `verify-fancam.sh` 在缺数据时整组跳过；后者只在 Mac 上运行。

## 开发前必须准备的东西

| # | 项目 | 谁提供 | 为什么需要 | 现状 |
|---|---|---|---|---|
| 1 | 《Trophy》源视频 | Gary | A 线全部任务 | 只在 Mac |
| 2 | v2 渲染脚本 + 194 个锚点文件 | Gary（从 Mac 导出） | v3 基于 v2 改；锚点作 A1 尺度标定参照 | ✅ 2026-12-09 已提供：脚本入库 `scripts/trophy/`，锚点在项目文件 |
| 2b | 更高分辨率的 Trophy 源（如有） | Gary | 现源仅 850×480，v2 已用满全高，v3 放大会糊 | 待确认 |
| 3 | 五人练习片 `videoplayback.mp4` + 冻结输入 `new-baseline-20261104-run1/` | Gary | B 线复现、r16 回归 | 只在 Mac |
| 4 | 12 条以上盲测视频 | Gary | C2 | 未备；需覆盖固定机位、手持变焦、切镜、相似服装、交叉遮挡、低清暗光 |
| 5 | 30–50 个场景的人工真值 | Gary 标注（工具在快照 `truth.py`） | 量化身份准确率 | 未标 |
| 6 | Mac 上可用的推理环境 | 已有 | 真实运行 | 已有，T0 后需复核 |

源视频、锚点、真值、成片都不入 Git（既定隐私规则）。

## 需要 Gary 决定的事

| # | 问题 | 选项与适用场景 | 默认建议 |
|---|---|---|---|
| 1 | PR #38 和快照分支怎么处理 | a) 按 T0 合流成一个新分支再合 `main`：之后所有人从一处开发；b) 保持分开：适合只想继续本机实验、不在云端开发 | a |
| 2 | 先做 A（v3 观感）还是 B（自动身份） | A：短期看得到成片进步；B：决定能否摆脱人工锚点、能否产品化。两者可并行 | 并行，A 先出成片 |
| 3 | 最终平台 | 仅 macOS 本地工具 / iOS App 本地处理 / iOS + 云端 GPU。影响 D 和成本（现预算 JPY 1,000/月不够云 GPU） | 阶段 1 结束、拿到耗时数据后再定 |
| 4 | 人脸辅助是否保留 | 继续实验（隐私、许可证需再审）或放弃、专注全身证据 | 保持默认关，B1 诊断后再定 |
| 5 | 长时间运行放哪 | Mac 本机（唯一能跑真实推理）或另配云 GPU（需付费，违反“免费组件”原则） | Mac |
| 6 | 云环境网络 | 若希望云端也能跑真实推理，需在项目设置里放行 `download.openmmlab.com`、`storage.openvinotoolkit.org`，且仍缺视频 | 不放行，云端只写代码和单测 |

## 已知风险

| 风险 | 影响 | 处理 |
|---|---|---|
| v2 的 85% 依赖人工锚点 | 容易误判自动链路已接近完成 | 报告中始终区分“人工引导”和“自动” |
| 12 条匿名轨迹多身份冲突 | 推广到全片可能错人 | 未裁决前不推广（蓝本已规定） |
| 五人片无音轨 | 音轨同步只能用 Trophy 验证 | A3 验收包含音轨 |
| 模型训练数据（COCO、Objects365 等） | 商业发布需法律复核 | 阶段 2 前处理 |
| Terraform state 只在本机 | 丢失后难恢复云资源 | 阶段 2 前迁远端 state |
| 38 个旧分支待删 | 混淆 | Gary 运行 `branch-cleanup/delete-stale-branches.sh`；PR #38 与 fancam 快照分支保留 |
