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

## 更早的记录

更早的交接（r15/r16 冻结、全片回归准备、首轮记录等）已于 2026-12-22 移到 [../archive/render-to-20261125.md](../archive/render-to-20261125.md)。
