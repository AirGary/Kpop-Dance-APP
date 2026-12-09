# 渲染组交接 · 2026-11-19

## 2026-11-26 B 保持结束后的平滑拉远

[44–56 秒调整前后同步对照](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/B-pullback-20261126/B-before-after-44-56.mp4)。左为用户认可的四点版，右为拉远版。第 1614 帧（53.800 秒）使用原保持框 (1619,22,2405,1418)，到第 1629 帧（54.300 秒）达到全画面 (0,0,2560,1440)。中间逐帧用对应时间的单张动态原画和连续扩大的裁切框，经同一留边函数合成。两端直接复用已认可版解码帧，末端 540×304 原图上下各留 328 像素。四点和原保持段均复用旧版，拉远不产生身份样本。

逐帧实测 16 个端点及中间框单调扩张；重新从原片构图与原版已编码帧相比，排除顶部文字后首末端平均绝对像素误差为 2.748、1.250（0–255）。完整解码退出 0，360 帧、30 fps、12 秒。实验入口为 tests/multimodel_render/preview_b_pullback.py。逐帧框、成片哈希与解码结果见同目录 validation.json。编码资源已释放。

## 2026-11-26 B 固定四点三栏短片已交付

第十四轮独立复审通过，按总控授权实际读取固定候选 f917aaeb，核验源片、r16 B 视频、实际映射及候选哈希。四笔 C0 写入映射副本，B 推断点从 343 增至 347。使用冻结渲染器从 0 秒编码到 56.5 秒。关闭侧复用原 r16 B。

[播放 44–56 秒三栏对照](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/B-face-f917aaeb-20261126/B-three-way-44-56.mp4)。从左到右为原片、冻结版、候选版。逐帧核对三路解码位置，左栏按冻结器取源帧公式同步。成片 1620×1024，30 fps，360 帧。第 1591–1599 帧标记样本间插值，第 1600–1614 帧单列 HOLD / NO NEW EVIDENCE。保持的是取景框，舞者画面仍正常播放。

候选前缀及三栏成片均由 ffmpeg 完整严格解码，退出 0、错误输出为空，ffprobe 计数分别为 1695、360 帧。前缀 SHA-256 为 c9e87d7627021d6aa7bc15ccdf8c43900f2df271358667384478414c210f6ac2；三栏 SHA-256 为 278ee2e61583c956acd5ab0e645f177bfbc3773efe5c661e8e7e5e7bdc96123c。渲染资源已释放，短片供视觉验收。

## 2026-11-26 B 四点局部实验的取景边界

只读复算在内存中将 530–533 的 C0 作为 2 号 B 的四个推断样本。冻结相机和最终裁切均只在 [1591,1615) 变化。逐帧检查表明 [1591,1600) 共 9 帧来自四点之间的插值；[1600,1615) 共 15 帧来自 0.5 秒保持，且相机和最终裁切均完全等于第 1599 帧。末点时间 53.303247198 秒，保持期限 53.803247198 秒；首个回到全景的是第 1615 帧（53.833333 秒）。未观察到首点前变化或第 1615 帧后的平滑传播。44–56 秒窗口全景回退从 312 降到 288 帧，其中 15 帧的变化须单列为定格保持。

三栏对照准备使用 [1320,1680) 共 360 帧，原片按冻结取帧规则同步，基线复用 r16 B。四点版由 0 秒运行至 56.5 秒再截取，以保留取景历史和窗口末端所需的前视帧。渲染须等待固定补丁的实际写入及关闭复原获独立复审、并收到总控资源许可。如果许可只覆盖证据窗口内展示，需要先确认如何限制末点后的 15 帧，再编码。本次只读复算退出 0。

## 2026-11-25 人脸辅助跟拍对照准备

首轮验证入口为 `tests/multimodel_render/check_face_comparison.py`，运行跟踪组的实际关闭与开启分支并检查回执。入口只接受本轮空增量。它从冻结观测、映射与锚点独立重建两组五人样本，调用实际相机和裁切函数覆盖全片历史，再与冻结回执核对 [1320,1680) 的回退区间。

2026-11-25 在项目本地 Python 执行下列命令，退出 0。两支均返回新增 0。五人的关／开相机和裁切分别逐帧一致，各 5,360 帧，窗口内逐段全景回退等于下表，恢复与反向损失均为空。执行器输出 `candidateGenerated: false`，未产生新视频。本次执行使用工作区回测入口，结果用于确认空增量行为，第二轮固定版本仍待交接。

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/check_face_comparison.py
```

第二轮按跟踪组已记录的 `replay(bundle, models, start, end, enabled=False)` 契约对接。候选须提供 `actualMappingsSha256`、`sourceSha256`、`windowSeconds` 和 `additions`。每个通过点沿用 `sample`、`time`、字符串 `member`、`candidate`、`track`、`anchorSamples`、`bodySamples`。渲染侧先核对版本与源、范围和时间戳，再核对成员原本缺失、候选索引有效且无占用、同一成员和同一候选在同帧无竞争。仅向映射副本写入全部通过的点并标作 inferred。空列表直接复用基线；未冻结、证据不符或门禁未通过时停止在候选生成前。当前验证入口对任何非空列表直接报错，待第二轮固定版本及授权后再接非空路径。

已建立只读测试入口 `tests/multimodel_render/face_comparison_baseline.py`。以五份已验证全片的渲染回执和视频 SHA-256，以及 r16 实际映射 SHA-256 锁定开关关闭侧。编号沿用原片首帧从左到右的 1–5 号。入口仅校验文件与打印 JSON，退出 0，11 个文件的哈希全部匹配。

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/face_comparison_baseline.py
```

固定审查窗口为原片时间 [44,56) 秒，即全片输出帧 [1320,1680)，每人 360 帧。以下台账由已验全片回退段与窗口求交得到。

| 片头编号 | 窗口内全景回退帧段 [起,止) | 帧数 | 秒数 |
| --- | --- | ---: | ---: |
| 1 / A | [1320,1321)、[1360,1654) | 295 | 9.833 |
| 2 / B | [1357,1669) | 312 | 10.400 |
| 3 / C | [1357,1660) | 303 | 10.100 |
| 4 / D | [1357,1672) | 315 | 10.500 |
| 5 / E | [1378,1680) | 302 | 10.067 |

后续接线等待总控提供跟踪组固定候选版本、身份决策证据和渲染资源授权。开侧入口消费其已决策的样本映射及推断来源，核对输入哈希、时间轴、成员 ID、候选框索引、同帧候选独占、允许变化范围和拒绝记录。先用现有 `geometry` 函数逐人从第 0 帧复算相机和裁切历史，确认关侧逐帧回退段与冻结回执一致。编码阶段复用关侧已验成片，从第 0 帧推演开侧取景历史，无缝覆盖到 56 秒，再按相同帧号展示两侧的 360 帧。两侧沿用 30 fps、540×960、检测框构图、hold 0.5 秒及相同推断标记规则。原片同步同帧对齐，比较产物写新目录，检查解码退出码、窗口帧数与首末帧号。

每号分别列出恢复帧段（关侧全景、开侧跟拍）、新增全景帧段（反向变化）、开侧全景总帧及净变化，并逐段记首个恢复帧、重新回退帧及技术原因。人工连续查看整个窗口，重点检查进入全景、恢复首尾与人群交叉处。每段按原片人物和片头编号判定跟对、跟错或无法确认，记录帧号／时间、实际跟到的编号和对应原片证据。几何恢复和画面身份分开记账，只有目检确认跟对的段才计入视觉恢复。5 号的冻结回退延伸出窗口，其恢复结论以窗口边界为限。当前只有冻结关侧数据，开侧结果待执行。

## 2026-11-25 五人全片跟拍测试

用真实 r16 执行产物的 1787 点 `maps` 与 `anchors` 作为五人样本来源，成员有映射但无对应锚点的时刻标记为 inferred。B 复用 r16。其余四人调用同一个冻结渲染入口，参数沿用 r16 的 178.661807 秒请求时长、30 fps、540×960、hold 0.5 秒和检测框构图。逐人串行执行。

原片首帧（0.000 秒，2560×1440）五人均可区分。按原画面候选框中心 X 坐标由左向右编号。1–3 号有首帧冻结锚点。5 号由 2.502 秒锚点和同款白字样上衣／黑长裤交叉核对，4 号由 21.805 秒锚点和同款白上衣／浅绿短裤交叉核对。21.805 秒是首个冻结五 ID 样本，其站位已经改变。

| 片头编号 | 内部 ID / 成片代码 | 首帧候选 | 框中心 X（原片像素） | 片头服装 |
| ---: | --- | ---: | ---: | --- |
| 1 | 0 / A | 3 | 819.1 | 宽袖白上衣、棕短裤 |
| 2 | 1 / B | 1 | 923.7 | 无袖上衣、深蓝短裙 |
| 3 | 2 / C | 0 | 1796.6 | 蓝外套、白裙 |
| 4 | 3 / D | 2 | 2006.8 | 白上衣、浅绿短裤 |
| 5 | 4 / E | 4 | 2122.1 | 白字样上衣、黑长裤 |

[片头编号证据](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/opening-numbered.jpg) · [服装和锚点复核](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/anchor-review.jpg)

四份新成片和复用的 B 均通过 `ffmpeg -v error -xerror` 完整解码，stderr 为空。五次 `ffprobe -count_frames` 均成功，逐份核对为 5,360 帧、178.666667 秒、540×960、30 fps，均为单一视频流。执行器退出 0。唯一渲染资源已释放。

| 片头编号 / 播放 | 回退帧 | 回退秒 | 回退比例 | 回退段数 | 本次编码秒 | 逐帧段证据 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [1 号](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-0-A.mp4) | 2,182 | 72.733 | 40.71% | 20 | 55.67 | [记录](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-0-A.json) |
| [2 号](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16/B-fixed-gap-r16.mp4) | 2,158 | 71.933 | 40.26% | 15 | 复用 | [记录](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-1-B.json) |
| [3 号](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-2-C.mp4) | 2,299 | 76.633 | 42.89% | 18 | 54.20 | [记录](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-2-C.json) |
| [4 号](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-3-D.mp4) | 2,210 | 73.667 | 41.23% | 25 | 54.33 | [记录](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-3-D.json) |
| [5 号](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-4-E.mp4) | 2,378 | 79.267 | 44.37% | 18 | 54.58 | [记录](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/five-member-full-20261125/videos/id-4-E.json) |

各回退段均由冻结相机和裁切路径判定为 `missing_track`，各片累计严格等于渲染回执。服装仅用于片头编号交叉核对，途中身份与构图仍待连续目检，具体遮挡或出画原因待视觉诊断。

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/render_four_members.py
```

## 2026-11-24 r16 全片实际执行（当前最新交接）

**结果：B 全片已编码，r10/r16 两版完整解码与媒体核验通过；实际映射、全片几何差异及 F7 回退台账已落盘。唯一重型渲染资源现已释放。** 未修改冻结生产代码、owner 或原媒体，未推理模型/MPS、提交、上传或部署。本节替代下文“仅准备/未授权”历史状态；全片人工视觉验收仍未完成。

### 实际命令、前置条件与执行证据

为同时保留真实 CLI 返回的实际映射，新增本组实验执行器 `tests/multimodel_render/run_full_regression.py`，不改冻结渲染脚本。实际命令：

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/run_full_regression.py
```

2026-11-24，cwd=/Users/garysmac/Documents/kpop翻跳，退出 **0**。执行器先核对133项冻结清单、r10 receipt的8项输入/代码及视频SHA，再实际调用 `rtk proxy <项目Python> -B tests/multimodel_tracking/check_full_regression.py <实验根> tests/multimodel_tracking/four-way-gap-preflight.json`，退出0；验证3组五人映射投影与28270次冲突拒绝探针。通过后才创建原先不存在的 full-regression-r16 目录。

编码通过 `runpy.run_path(..., run_name='__main__')` 执行**原封不动的冻结 CLI**，sys.argv 为计划中的 `scripts/render-combined-trial.py <实验根> /Users/garysmac/Downloads/videoplayback.mp4 <输出目录>/B-fixed-gap-r16.mp4`，无 `--mask-framing`。实际 argv 保存于 validation.json 与 actual-mappings.json。这一包装仅捕获真实执行结束的 maps/anchors/samples，而不是将冻结候选报告当作实际采用映射。脚本渲染返回无异常，执行器及原逻辑均成功；完整编码调用外层耗时55.044555s，原receipt wall=54.8671345s。

**真实资源口径：** 原receipt Python进程生命周期峰值RSS=283803648字节（约270.7MiB），不包含ffmpeg子进程；同一进程先执行预检，故RSS不是隔离测得的纯渲染峰值。receipt wall包含输入哈希、准备与render调用，不含后验hash/receipt写入；执行器之后的解码/probe和像素比较另行执行。新片46,688,707字节，只编码1份代表候选。

### 实际映射与技术回归

实际 maps 共1787点，五人数量为0:962、1/B:1002、2:936、3:946、4:919。逐项检查全部r10已有分配保持、无重复候选占用；缺口外1727点五人映射完全不变。实际新增恰为288–347共60点，仅B，inferred=343。实际完整 maps、anchors、样本时间/box、输入与CLI来源见 actual-mappings.json；供跟踪/审核组独立核对。

| 指标 | r10复用基线 | r16候选 |
|---|---:|---:|
| 实际读取帧数 | 5360 | 5360 |
| 容器时长 | 178.666667s | 178.666667s |
| 尺寸/帧率/音轨 | 540×960 / 30/1 / 无 | 540×960 / 30/1 / 无 |
| focused | 3034 | 3202 |
| observed / bridged | 1840 / 1194 | 1840 / 1362 |
| fallback | 2326（77.533333s） | 2158（71.933333s） |
| 完整decode / count_frames probe退出码 | 0 / 0 | 0 / 0 |

实际逐版运行 `rtk proxy ffmpeg -v error -i <绝对mp4路径> -f null -` 和 `rtk proxy ffprobe -v error -count_frames -show_streams -show_format -of json <绝对mp4路径>`；4条命令全部退出0，decode stderr为空。baseline decode/probe耗时1.298/7.094s，candidate为1.304/7.212s；完整argv和原始输出保存在validation.json。输入/代码及媒体哈希再次匹配。另 `rtk proxy git diff --check` 退出0；未将其视作未跟踪代码测试。

全片真实 `_camera_boxes` + `_stable_crops` 复算，帧索引从0起，区间右端不含：

- **新增focused：仅[877,1045)，即[29.233333,34.833333)s，168帧/5.6秒；反向focused损失0。**
- **最终裁切差异：[856,1123)，即[28.533333,37.433333)s，267帧。** 差异范围比新增focused宽，不将映射缺口外不变误称为全部画面不变。
- 相机框/推断标记差异：[850,1045)、[1046,1051)、[1054,1057)；从1057帧起相机输出相同。
- 已诊断尾部差异：相同相机框输入在 `_stable_crops` 中仍继承此前previous/velocity及尺度限制；两版在诊断中从1057帧同起点重置裁切状态后结果相同。实际运行在1123帧共同missing_track触发状态重置，因此从1123帧直至片尾裁切完全相同。诊断重置未用于成片，没有改算法；证据见crop-history-diagnosis.json。
- **r15一致性：0–36s前1080帧实际相机和裁切完全相同；顺序解码r15 combined与r16，1080帧BGR逐像素比较，差异帧0、MAE=0、最大通道误差0。** 这是实测一致，不是假定有损编码必一致。两片编码总长不同，完整文件SHA当然不同。

### F7 全片回退台账

geometry.json 的 fallbackLedger 对两版逐段记录 `[startFrame,endFrameExclusive)`、起止秒数、帧数、秒数和真实裁切模式。以下为候选全部15段；技术原因全部是渲染路径返回 **missing_track**，geometry_unfit=0。这只说明没有可用跟拍裁切，不证明现实原因是遮挡、出画或切镜；每段 visualCause 均为待视觉诊断。

| 候选帧段[start,end) | 秒段（约） | 帧数 | 秒数 |
|---|---|---:|---:|
| [184,229) | [6.133333,7.633333) | 45 | 1.5 |
| [1123,1165) | [37.433333,38.833333) | 42 | 1.4 |
| [1189,1264) | [39.633333,42.133333) | 75 | 2.5 |
| [1357,1669) | [45.233333,55.633333) | 312 | 10.4 |
| [2014,2041) | [67.133333,68.033333) | 27 | 0.9 |
| [2086,2131) | [69.533333,71.033333) | 45 | 1.5 |
| [2440,2449) | [81.333333,81.633333) | 9 | 0.3 |
| [2725,2860) | [90.833333,95.333333) | 135 | 4.5 |
| [3010,3247) | [100.333333,108.233333) | 237 | 7.9 |
| [3391,3694) | [113.033333,123.133333) | 303 | 10.1 |
| [3712,3889) | [123.733333,129.633333) | 177 | 5.9 |
| [4321,4363) | [144.033333,145.433333) | 42 | 1.4 |
| [4429,4576) | [147.633333,152.533333) | 147 | 4.9 |
| [4771,5233) | [159.033333,174.433333) | 462 | 15.4 |
| [5260,5360) | [175.333333,178.666667) | 100 | 3.333333 |

整数累计2158帧严格等于候选receipt，秒数按总帧/30为71.933333。baseline为同15段再加[877,1045)的168帧，共16段2326帧/77.533333秒，同样严格匹配receipt；完整精确帧段均在JSON中。

### 产物、冻结与下一依赖

产物根为 `/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16/`。新片入口：[B-fixed-gap-r16.mp4](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16/B-fixed-gap-r16.mp4)。

| 产物 | SHA-256 |
|---|---|
| B-fixed-gap-r16.mp4 | e0123fbc3f8525373d2ac0a33f243e94c0b2c6c0144a9ebe264b15a32cf02682 |
| B-fixed-gap-r16.json | e64d256c2a89b59425ec12b99cc4f49246f338adfc986b0009cf4ef1955b4f81 |
| actual-mappings.json | 40e5901465f2dd85c975609b45da87f3d210344f20138b5dce8b14d14803286f |
| geometry.json | 079401cf0eb848240fd6697eb0d72efed59c58d8dbea50bee1bbc9893cfc5727 |
| validation.json | 20718e5e1faa1206342f04f072d5af3d9c0407d95981961405849da9792fac74 |
| preflight.json | 4478d0186586059091a729bde22ddf8b0fc404f89a70fee5e4998fe571ded1a7 |
| crop-history-diagnosis.json | 548b8bce592dcb38f9dc3da542c5684040c77f7c30da4065bf3e8d5100efcff0 |
| tests/multimodel_render/run_full_regression.py | 0102e87321f0b93a8042ad8e707368c4ce96f7fe940a18d805ac53e695c4cb18 |

新执行器带有绝对路径及已存在输出拒绝门禁，**不要直接重跑**；否则会正确拒绝覆盖。其它组可只读复算JSON/冻结输入，若需再次编码须由总控分配新目录与资源。尾部诊断以 `rtk proxy env ... .local-ai/venv/bin/python -c ...` 读取actual-mappings后重算真实函数并写新诊断JSON，退出0，约0.597s，没有再次编码。

技术回归未证明全片零错人或取景可接受；其它四人没有生成全片成片，12条冲突仍未视觉裁定，无音轨同步样本，盲测未执行。交跟踪组审核实际映射，独立组审核新媒体、参数、几何和F7证据，随后人工连续观看整片，特别注意28.53–37.43s过渡及台账区间。Stage不自动验收，资源已释放，所有产物保留。

## 2026-11-20 全片回归准备（当前任务，仅计划）

用户对 27–36s 右侧 r15 候选反馈“右边的结果很好”。按总控调度准备全片回归；这不是全片或 Stage 验收。当前 **未获得重渲染/MPS 资源，未执行下列编码命令，未创建输出目录**，生产代码继续冻结。

### 最小执行方案与范围

复用已存在且重新核验通过的 r10 全片基线，只新增编码一份固定缺口候选全片。现有 render-combined-trial.py 本身已经使用 duration=178.661807，因此无需改脚本或另写全片包装器。沿用 r15 检测框构图，不启用 `--mask-framing`。

只允许在 observations 采样索引 288–347 给成员 B 增加现有 60 个候选，其余 1727 个采样映射以及所有已有成员分配保持 r10。共享全片冲突门禁只用于拒绝这些新增候选，**不沿全片匿名轨迹推广、不新增其它缺口、不修订12条冲突轨迹**。原 B 样本 942→1002、inferred 283→343；这些计数为前置条件，实际执行后重新核对。三种模型在本冻结输入上的完整样本与参数已证明相同，本轮只编码一份代表候选，不将单份成片声称为三次独立运行。

复用 r10 的依据：本次只读命令重新核验其 receipt 记录的 8 项输入/代码哈希及全片视频 SHA 全部匹配，同时 r15 准备清单 133 项再次匹配，退出 0，约 0.210s。r10 视频 45,694,707 字节，SHA-256=`811c8c4e10dd6da62c6ea4ff3682bec0fd5be6c663b9793fabb5640eb5763016`。参数均为同一冻结 preview_render.py、178.661807s 请求时长、30fps、540×960、hold/.5、相同 anchors 推断规则；输入变化只有固定缺口新增点。旧 r10 不能补记本次运行性能，但可作为核验过的全片对照。若后续核验失配，停止复用并交总控处理，不覆盖历史基线。

### 精确输入与输出

- 源片：`/Users/garysmac/Downloads/videoplayback.mp4`。
- 实验根：`/Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb`。冻结 JSON、两份 replay、120 张 mask 与代码按 preparation-final.json 的 133 项清单核验；实际 full CLI receipt 会记录自身消费的文件。
- 复用基线：实验根下 `new-baseline-20261104-run1/B-offline-quality-r10.mp4` 及同目录 `B-offline-quality-r10.render.json`。
- 拟新增目录：`/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16/`，位于本组既有授权产物子树；本次确认不存在。
- 拟输出：`B-fixed-gap-r16.mp4`、脚本生成的 `B-fixed-gap-r16.json`、后续解码/媒体信息/哈希核验生成的 `validation.json`。不复制或改写 r10，也不覆盖 r15。

### 拟执行命令（等待总控资源授权）

cwd=/Users/garysmac/Documents/kpop翻跳。运行前先重新核验冻结清单、r10 视频及 receipt、五人映射保留/排他检查结果，并确认目标目录不存在；任一不满足则停止。

```sh
rtk proxy mkdir /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python scripts/render-combined-trial.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb /Users/garysmac/Downloads/videoplayback.mp4 /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16/B-fixed-gap-r16.mp4
```

目录创建与编码分别检查退出码，不使用覆盖选项。请求时长178.661807s 向上取整为 **5360帧 / 178.666666667s**；必须与基线一致。只用本地 CPU/FFmpeg，不重跑模型/MPS。按 r15 每版38s编码约10s线性估算，单份约47s，预留1–3分钟编码窗口；两版完整解码/probe另预留1分钟。仅估计，执行时记录真实 wall、每阶段退出码、Python峰值RSS（不含ffmpeg子进程）。Python峰值参考 r15约300MiB，不能保证全片相同；磁盘预留200MiB用于新片及临时编码，不引入付费资源。

### 解码与回归计划

对下面两个精确文件分别执行 `rtk proxy ffmpeg -v error -i <文件> -f null -` 和 `rtk proxy ffprobe -v error -count_frames -show_streams -show_format -of json <文件>`，通过 subprocess argv 调用并把完整命令、退出码、stderr、媒体JSON写入新 validation.json：

1. `/Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb/new-baseline-20261104-run1/B-offline-quality-r10.mp4`
2. `/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16/B-fixed-gap-r16.mp4`

检查实际读取5360帧、540×960、30/1fps、约178.666667s、无音轨；再次核对所有输入/代码/新片哈希与receipt。使用真实相机/裁切函数逐帧核对全片几何差异与新增/损失区间，不能仅凭映射未变推断画面未变；重点关注缺口后的尺度历史传播、保持/回退边界及片尾。将新片0–36s与已认可r15候选做同帧解码画面比较，验证短片效果被保留。五人映射排他/保留由跟踪组证据配合，B单人全片输出不能代替其它四人的视觉验收。

独立审核与人工随后连续观看全片（快速位移、交叉、遮挡、出入画、头脚、尺度变化），新片正确身份/构图仍待判定。无音轨无法验证有音轨同步。失败时保留日志和现有产物，不覆盖重跑；渲染器本身可能清理其私有临时文件，不额外清除已生成文件。完成或失败均释放资源。当前仅修改本报告，无模型推理、视频编码、提交、上传或部署。

## 2026-11-20 视觉验收准备：168 帧的精确位置

只读复算结果：C-BIoU、SAM、combined 三版完全相同，baseline 回退而候选 focused 的新增区间只有一段，**全部位于 27–36 秒内**。

| 口径 | 精确结果 |
|---|---|
| 输出帧索引（从 0 起，含两端） | 877–1044 |
| 人工播放器帧序号（从 1 起） | 878–1045 |
| 首帧 PTS | 877/30 = 29.233333333 秒 |
| 末帧 PTS | 1044/30 = 34.800000000 秒 |
| 帧占用时间区间（右端不含） | [877/30, 1045/30) = [29.233333333, 34.833333333) 秒 |
| 新增几何 focused | 168 帧 / 30 = 5.6 秒 |
| 27–36 秒外新增 | 0 帧 |
| baseline focused 而候选回退 | 整个 0–38 秒内 0 帧 |

这里是输出 CFR 帧索引，不是 observations 的采样索引，也不是源视频帧号。动态复核应继续完整观看 27–36 秒以包含进出过渡，重点标注上述 5.6 秒中真正保持 B 身份且构图可接受的部分。**几何 focused 不证明正确身份；尚未获得 5.6 秒正确身份取景增益，也不能据此宣布至少 4 秒视觉门槛通过。**

方法：以 r15 receipt 的 133 项冻结输入/代码哈希先逐项验证，从 paths baseline 依次应用 early-reentry 与 quality 的 allMemberChanges，按 receipt.comparison 的四列重建四版 1787 个样本，使用各版 receipt 中的 inferred_times。调用真实 `_camera_boxes(samples, times, 1140, 30, inferred_times=..., missing_policy='hold', hold_seconds=.5, expire_scale=True)`；再按实际 render_preview 的 held_frames 逻辑调用真实 `_stable_crops`（源片元数据 2560×1440），以裁切 bounds 非空判定最终 focused。四版 camera box 非空与最终 focused 逐帧完全相等；复算回退数也逐版等于 receipt 的 230/62/62/62，因此不是仅将非空候选当成可渲染结果。

实际执行：`rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python -c '<只读复算程序>'`，2026-11-20，退出 **0**，0.753 秒。内联程序执行上述加载/哈希/重建/相机与裁切步骤，关键区间提取如下（四版 focused 数组均长 1140）：

```python
gain = [i for i in range(1140)
        if not focused['baseline'][i] and focused[name][i]]
loss = [i for i in range(1140)
        if focused['baseline'][i] and not focused[name][i]]
outside = [i for i in gain if not 810 <= i < 1080]  # [27, 36) × 30fps
bands = []
for i in gain:
    if not bands or i != bands[-1][1] + 1:
        bands.append([i, i])
    else:
        bands[-1][1] = i
# 各候选：len(gain)=168, loss=[], outside=[], bands=[[877, 1044]]
```

仅打开源片读取宽高元数据，没有模型推理、视频编码或连续解码；没有运行会在审核目录创建临时文件的审核脚本。冻结生产/测试代码、receipt、媒体和 owner 均未改动，仅更新本报告。下一步仍为独立/人工连续动态判定。

## r15 真实渲染与解码完成（当前最新）

总控在独立固定版本复审后授予唯一重型渲染资源。本次按下方冻结命令加 `--render` 执行，未修改任何执行代码或 owner 文件。开始前 133 项文件哈希全部匹配且输出目录不存在；四版顺序编码成功，退出 0。现已完成编码与逐版验证，**释放重型渲染资源**。状态为短片已生成 / 已解码验证，动态身份与构图验收仍未完成，不表示 Stage 完成。

实际命令：

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/compare_short.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb /Users/garysmac/Downloads/videoplayback.mp4 /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15 --render
```

实际 wall=41.917431167 秒，Python 进程峰值 RSS=314212352 字节（约 299.7 MiB），**不包含 ffmpeg 子进程**。wall 包含准备、四次渲染和哈希；每版 render_preview 调用耗时如下。运行环境 Python 3.11.15 / OpenCV 4.11.0 / NumPy 1.26.4。没有 MPS 推理、上传、提交或部署。

| 版本 | render 调用秒数 | 帧数 | 回退帧 | 解码 / probe 退出码 |
|---|---:|---:|---:|---|
| baseline | 10.263108 | 1140 | 230 | 0 / 0 |
| cbiou | 10.209047 | 1140 | 62 | 0 / 0 |
| sam | 10.003024 | 1140 | 62 | 0 / 0 |
| combined | 9.691229 | 1140 | 62 | 0 / 0 |

全部媒体为 38.000 秒、540×960、30/1 fps、实际读取 1140 帧、单视频流、无音轨。四版逐一运行以下命令（F 为对应绝对 mp4 路径；完整实际 argv/退出码/ffprobe JSON 已保存 validation.json），不是只检查文件头：

```sh
rtk proxy ffmpeg -v error -i F -f null -
rtk proxy ffprobe -v error -count_frames -show_streams -show_format -of json F
```

通过 Python subprocess.run(argv) 顺序执行共 8 次媒体命令，全部退出 0，解码 stderr 为空；外层验证程序退出 0。复核 receipt 内 133 项输入/代码哈希及 4 个输出哈希全部通过。单模型与组合三份视频 SHA-256 完全相同，符合本次冻结样本完全相同的预期；不代表其它视频模型表现相同。230−62=168 帧仅为本次 0–38s 输出的回退差，不能直接认定为正确身份取景增益或视觉验收。

产物根目录：`/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/`。

| 产物 | SHA-256 |
|---|---|
| baseline.mp4 | 00291d2830d7f3cc4320ff811235813d9e580486bfce04e9634fc7d4d93a588f |
| cbiou.mp4 / sam.mp4 / combined.mp4（各自独立编码） | e58c27485b87a5dc65ab12e022b5190013211caba01a22a5359ea569ea5ae156 |
| receipt.json | 9e1e449ee0cd34b4b840e2198d8c6ab1a7776544d07d939a93dcc6238e04ed46 |
| validation.json | 2f324e83222d88a6179d0cc236cdc77c228a450991df1fe30c9d46f72c927639 |

连续动态复核入口（打开后拖到 **00:27**，连续观看至 **00:36**；全部保留从 0 秒开始的尺度历史）：[baseline](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/baseline.mp4)、[C-BIoU](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/cbiou.mp4)、[SAM](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/sam.mp4)、[组合](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/combined.mp4)。

下一依赖：独立验收复核实际 receipt/媒体，连续观察错人、前景遮挡、头脚裁切及拉近/拉远。未进行动态视觉裁定、全片回归、盲测或有音轨同步验证。无失败/半成品需处理；原产物全部保留，不覆盖重跑。报告以下冻结前状态按历史保留。

## 当前冻结交接：R1 / R2 / R3 / R4

状态：2026-11-19，轻量修改完成并重新验证，以下版本冻结待独立复审。未重渲染、未动态验收、未提交；未修改 owner worktree 或其他组文件。之前用量中断未丢失代码，本次恢复核对后无需再次修改代码，只更新本报告和新 dry-run 证据。下文“首轮历史记录”不代表当前代码与运行计划。

### Task / Completed

- R1：按修正后的冻结 anchors 标记 inferred。r10 原有 283 点保留，新增离线 60 点同样标记；检测框和蒙版构图均覆盖测试，缺口外原 B 框保持不变。
- R2：实际 render-combined-trial.py 调用跟踪组的 load_frozen_anchors、preflight_gap、preflight_candidate。完整/短片 replay 360 点前缀必须一致；拒绝不新增候选，保留 baseline。pending 后仍检查同轨唯一候选、.35 置信度、双向蒙版 .8 一致性/.8 覆盖；阈值与安全比较入口对齐，未放宽标准。门禁异常向外抛出，不跳过后继续新增。
- compare_short.py 每次现场运行安全 compare-gap-models.py，完全不读取旧 four-way-gap.json；核对双方 preflight 完全相同，并逐点核对 combined 框与实际渲染入口相同。真实准备产物的 comparison 已与跟踪组 four-way-gap-preflight.json 完整相等比较通过。
- R3：新 receipt 记录明确参数、每版 inferred 时间、输入/代码/源片/120 张蒙版哈希、运行时 Python/OpenCV/NumPy 版本、wall time 和 Python 进程 RSS 口径；真实编码时记录媒体哈希及每版 render_preview 耗时。运行前后校验文件哈希；不倒填历史模型推理 provenance。
- R4：短片入口从各版样本与修正 anchors 单独计算 inferred 集合，不再对 list 执行集合交集，也不把组合版 inferred 集合误用于其它版本。新增实际准备入口回归测试。

### Verification

本次恢复后的实际命令（cwd=/Users/garysmac/Documents/kpop翻跳，本机 macOS，现有 Python 3.11 环境）：

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python -m unittest discover -s tests/multimodel_render -v
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/compare_short.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb /Users/garysmac/Downloads/videoplayback.mp4 /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15
```

测试退出 0，**3 tests、0 failures/errors，4.587 秒**。分别覆盖真实准备入口、真实输入加合成冲突后的生产渲染入口拒绝、两种构图的 inferred/参数/receipt/缺口外框保持。仅编码调用 mock，未创建视频。R2 反例在接线前实际失败（退出 1，仍新增 60 点），接线后新增 0；R3 receipt 测试修改前 KeyError(parameters)，补齐后通过。R4 的旧 TypeError 已由独立审核复现，本轮真实 dry-run 与新增测试均通过。

准备命令通过 Python subprocess.run(argv, capture_output=True, text=True) 实际执行（子进程使用 rtk proxy，环境继承上面的 PYTHONPATH），子进程及外层退出码均 0；以 exclusive create 保存 stdout JSON 到 `tests/multimodel_render/preparation-final.json`。rendered=false，四组 38s 参数相同，singleModelsEqualCombined=true；baseline 942/283、其余 1002/343（B 样本 / inferred）。真实 preflight 为 identity=1、pending、360 点前缀一致、12 条冲突轨迹，仍须局部模型证据。

本次 dry-run 实测 wallSeconds=2.264532875007717，processPeakRssBytes=118095872。**这是准备耗时与 Python 进程生命周期峰值，不是编码性能，也不含 ffmpeg 子进程内存。** 真实执行时各版 renderWallSeconds 单独计时；整体 wall 包括准备、编码与哈希。当前 standalone 渲染 receipt 的 wall 到 render_preview 返回为止，不含后验哈希/receipt 写入，scope 字段已说明。RSS 在 macOS 用 ru_maxrss 字节；其它平台按 KiB×1024，当前只实际验证 macOS。

另以 `rtk proxy .local-ai/venv/bin/python -c ...` 逐项核对 preparation-final.json 的 **133 个文件哈希**、新 comparison 与跟踪组安全产物完全相同、三份本组 Python 的 ast.parse：退出 0，全部通过。`rtk proxy git diff --check` 退出 0（不涵盖 untracked 文件）；`rtk proxy git status --short` 退出 0，未清理任何已有 dirty。

### 当前冻结 SHA-256

完整 133 项输入和执行代码清单位于 preparation-final.json 的 files。它包括源片、两份 replay、五份冻结 JSON、120 张 mask、共享 preflight、比较脚本和 owner 渲染器，所有哈希已再次逐文件验证。以下是审核入口需要更新的当前清单，取代首轮哈希：

| 文件 | SHA-256 |
|---|---|
| scripts/render-combined-trial.py | b5e306adccd6f7dbdfa48c36a1fb16efbd9914976b11f8b55e98865df5d5a9ad |
| tests/multimodel_render/compare_short.py | e4e2324746fbe4e7cea02be9d91064752d8893f996152e3c3286d0a0e69e4b9a |
| tests/multimodel_render/test_inferred_times.py | ed44ef7d4089543606a80dda7ae738d28fca4d4548df09f19c0db4b4f5c0f743 |
| scripts/audit-track-identities.py（只读依赖） | 4c4c17e1e5af21bbf0f73577ac9618a84b4c6f10621236438bd7013db80bd1a5 |
| scripts/compare-gap-models.py（只读依赖） | bdb4b46535c647d8fe97980334619871c0474b0cf1108ee8298a3ecab7f81d58 |
| tests/multimodel_render/preparation-final.json | f26e5db0674a7dfd524e6460b21776777c79776f38010ec21ff5541c3e51187a |
| owner preview_render.py | 2a7654a9a49a90af4fd62aa53b43a469a0f9b904d9ce0d02bd7f8e79c89fccb1 |
| 源片 | f2aa1bc6cc5fade80c848db38b83e862c4c5c25dd7dfef722e97294dd29aa12c |

中断前 preparation-r2.json 保留为历史准备证据，不覆盖；本次无生成媒体。报告自身不放入运行期代码哈希，避免自引用。

### Documentation / Risks / Next

只更新本报告，蓝本及项目状态由总控维护。当前轻量门禁不替代真实同参数成片、解码和动态取景检查；R1–R4 是否关闭由独立审核裁定。SAM 列使用共享匿名轨迹冲突筛选，不能描述为完全脱离轨迹的纯 SAM。固定片段之外的切镜、任意缺口、全片回归和盲测均未支持/验证。源片无音轨，有音轨保留和同步未验证。历史模型权重/推理 provenance 缺失仍保留限制，本次仅重新消费冻结输出。

请总控交独立审核更新 check_render_prefix.py 的显式冻结清单，并复跑前 0–36s 的短片/全片几何一致性；本组不改审核文件。之后由总控授予资源才能运行上面的准备命令加 `--render`。媒体仅写已授权 `/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/`，四版顺序编码，0–38s 保留历史与平滑尾部，重点观看 27–36s；预计 2–8 分钟仍为未实测估计。目录已存在时入口拒绝覆盖。未 commit/push、上传或部署，无新增费用。

---

## 首轮历史记录（旧哈希、旧命令不再作为当前运行计划）

## 结果与根因

历史 render_quality_r10.py 读取 anchors.json 并应用 early-reentry-continuity-full.json 的 anchorChanges，再把非锚点 B 的时间传给 inferred_times。旧 render-combined-trial.py 未传这个参数：r10 的 283 个推断样本和新增 60 个补轨样本全部失去来源标记。preview_render._camera_boxes 会让这些框更新可信尺度历史，因此既影响 observed/bridged 统计，也可能影响取景；旧 r13/r14 不能作为参数公平的构图对照。

最小修复恢复相同 anchors 更新及身份一致性断言，向 render_preview 传入 inferred_times，并在 receipt 记录 inferredB。没有修改补轨算法、阈值、模型或 owner 渲染器。

固定输入实际结果：r10 为 942 个 B 样本 / 283 inferred；三种补轨均为 1002 / 343。four-way-gap.json 的 C-BIoU、SAM、组合与当前脚本生成的检测框在全部 1787 个样本上相同（缺口外沿用 r10）。这只是该冻结输入的结论，不代表模型泛化相同。

## 验证记录

环境：主工作区 .local-ai/venv/bin/python，显式 PYTHONPATH 指向只读 owner backend/workers/analysis；PYTHONDONTWRITEBYTECODE=1 避免写 owner 缓存。

实际命令（工作目录为 /Users/garysmac/Documents/kpop翻跳）：

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python -m unittest discover -s tests/multimodel_render -v
```

- 修复前：退出 1，1 test、2 个 subtest 失败（检测框与 mask-framing 两种），均因漏传 343 个 inferred 时间。
- 修复后最终运行：退出 0，1 test、2 个 subtest 通过、0 失败，1.535 秒。检查真实冻结 JSON/PNG 的处理结果、缺口外每个 B 框保持原值、duration/hold 参数。仅 render_preview 编码调用被 mock；没有声称视频测试通过。
- `rtk proxy git diff --check`：退出 0。分配文件为 untracked，因此此命令不能替代其测试或独立审阅。
- 不加 PYTHONPATH 的导入探针退出 1：ModuleNotFoundError；已确认需要 owner 源码。祖先 AGENTS.md 路径查询退出 1（所查四个位置均不存在）；遵循用户注入指令与蓝本。TokenSave 索引无及时响应，终止后直接读取文件，未获得索引证据。

短片准备实际命令：

```sh
rtk proxy env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/garysmac/.codex/worktrees/6985/kpop翻跳/backend/workers/analysis .local-ai/venv/bin/python tests/multimodel_render/compare_short.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb /Users/garysmac/Downloads/videoplayback.mp4 tests/multimodel_render/short-r15
```

退出 0，0.713 秒，rendered=false，singleModelsEqualCombined=true；验证 combined 与冻结对照一致，读取并哈希 120 张 PNG，未编码也未创建输出目录。

## 冻结哈希（SHA-256）

实验根：/Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb；以下冻结 JSON 位于其 new-baseline-20261104-run1/，除特别标注。

| 文件 | SHA-256 |
|---|---|
| scripts/render-combined-trial.py | 2781d1909f269900bf6060927fa3302fde848130bf79b72cf385e2dc6f9dd88e |
| tests/multimodel_render/test_inferred_times.py | 0046f206b471163147810820ee72bae10d5bf26b625cb533b1426e2668f795ab |
| tests/multimodel_render/compare_short.py | 96a081a0fd30198230fc5897eede7146df222334db89e6fe4185c4da4358be3e |
| owner preview_render.py | 2a7654a9a49a90af4fd62aa53b43a469a0f9b904d9ce0d02bd7f8e79c89fccb1 |
| /Users/garysmac/Downloads/videoplayback.mp4 | f2aa1bc6cc5fade80c848db38b83e862c4c5c25dd7dfef722e97294dd29aa12c |
| observations.json | 8943377c5360693417607f4d457bfe29ad154bd448570454d0a73c425c310ee1 |
| paths.json | 8dfa2f7c999fd31094c47f65b4f566d658b564bbc8083f1f9d3bb4a084805f94 |
| anchors.json | d12fe2b0bc1023ed8af85e0af0f9157c9b9211496942136fb6a6848009d00e7f |
| early-reentry-continuity-full.json | 83940b284baf9ffc9b3c407c8fc7d8942fbcf7c31c7ee8c7d6dd01b384d63421 |
| quality-offline-gap-fill.json | 4c8689cd8d3258139d83d552c18effda0583b2f641fe1c220c1cc74a92062a77 |
| 实验根/four-way-gap.json | db2a4166b042dfd6bf5709d0b67849040f5d7d8a170c4efc80e590d4a4ab62e7 |
| 实验根/cbiou-replay-36s.json | 0ecc60b5232e4641534d5b6ef3da9772d9275f21776138f8f3ce40a0d57138e2 |
| 120 张 mask 清单摘要 | 8366f71c7373f2acb674378fb288ef03dc8a07ced63f9e4455b17254a494eea7 |

mask 摘要算法：将 sam-gap-run1/{forward,reverse}/00288.png…00347.png 的实验根相对路径映射至文件 SHA-256，json.dumps(mapping, sort_keys=True).encode() 后 SHA-256。上述源片已实际重新哈希，与历史 r10 receipt 一致。其余冻结基础 JSON 和 owner 渲染器也与历史 receipt 相同。

## 下一步：总控资源许可后

拟运行上面的 compare_short.py 命令加 `--render`，默认拒绝已存在输出目录。四版 baseline/cbiou/sam/combined 顺序编码，输出到 tests/multimodel_render/short-r15/，保存带输入/代码/成片哈希的 receipt.json。参数统一：0–38s、30fps、540×960、hold、0.5s、按 anchors 决定 inferred_times。保留 0–27s 历史是为了复现可信尺度记忆；不把源片裁到 27s 后重置尺度。36–38s 为平滑尾部，重点动态验收区间 27–36s。四版共 4560 帧，预估 2–8 分钟（未实测，取决于本机负载）；不需要 MPS 推理。若总控希望避免三个完全相同输入的重复编码，可另行决定复用成片，但本入口会独立编码四版。

之后逐版运行 `rtk proxy ffmpeg -v error -i tests/multimodel_render/short-r15/baseline.mp4 -f null -`（其余文件同样执行）并记录退出码；提供本地 mp4 的 27–36s 连续播放入口，由独立验收复核身份、拉近/拉远、头脚和前景遮挡。源片无音轨，无法验证有音轨保留与同步。

未执行：真实编码、解码、动态视觉审查、全片回归、盲测、产品集成。没有发布、云成本或素材上传。旧 r13/r14 保留；本次未改共享状态或 owner 文件。等待总控调度和独立审核，不自行扩展工作。
