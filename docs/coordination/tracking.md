# 跟踪组交接（2026-11-19，Asia/Tokyo）

## B 局部重接实验固定候选 v1（2026-11-26）

用户授权的局部规则在 44–56 秒的真实 CPU 回测中通过。120 个样本上仅提出 B（片头 2 号、内部 ID `"1"`）的四个固定候选，样本 530–533 全部使用检测框 C0，对应 53.003–53.303 秒。44–56 秒原有 71 个分配，应用到映射副本后为 75 个。逐项验证 r16 的 1,787 个样本，仅这四条变化，原分配覆盖与同帧重复占用均为 0。窗口外、样本 534 及其他成员没有新增。此产物为跟踪实验候选，还未渲染。

局部规则沿用 YuNet/SFace 的脸质量、唯一归属、三个参考锚点、0.50 相似度和 0.10 分差。至少连续四个样本，同一成员每帧只有一个候选胜出。人体框用 IoU ≥ 0.40、双向候选差 ≥ 0.12 的唯一连接。每点至少有两个 1.2 秒内的同段直接证据支持，HSV 距离 ≤ 0.42。新规则允许这组局部证据替代缺失的冻结近邻，仍拒绝冻结成员或检测框占用、身份竞争、歧义和出界。局部路径不读取全局匿名 ID 作为身份条件，匿名轨迹 12 的历史冲突照旧保留。默认关闭，实时入口仅允许此四点试验，通用判定器另以内部 ID 3 的合成数据验证。

[固定候选 JSON](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55/B-local-530-533-v1.json)，SHA-256 `f917aaebdff4b89fee4088f8579931159614e2c5e8e23dbe3a08c5874b88cb7c`。渲染组读取其中 `additions` 的 `sample/time/member/candidate`，按文件内 `actualMappingsSha256` 核对冻结底图，再向副本添加四点并标为推断。渲染应保持原有推断标记。文件自带模型、源片和代码 SHA-256，只记录判定与下标。

实测命令退出 0，跟踪组 30 个测试全部通过。新增测试覆盖默认关闭、错误身份、归属歧义、并行身份竞争、冻结占用、局部身体连接歧义、外观不一致及出界。对产物另做独立副本应用检查，并复验原 r16 的 131 项关联哈希与 5 个产物哈希。

```sh
rtk proxy .local-ai/venv/bin/python -B tests/multimodel_tracking/face_gap_replay.py /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16 .local-ai/face-zoo-48b10fa --enable-local-trial
rtk proxy .local-ai/venv/bin/python -B -m unittest discover -s tests/multimodel_tracking -v
```

## B 的四点独立短轨验证（2026-11-26）

仅核对 2 号 B 的样本 530–533。四点都可从原画面核回深色无袖上衣、深蓝短裙的 B。每帧只有一个脸通过检测与归属检查，唯一落入候选 C0 并达到原 SFace 门槛。四帧的冻结人体映射及锚点均为空，C0 无占用。其他成员没有提案。证据见 [四帧原画面](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55/samples-01.jpg) 和 [逐样本记录](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55/decisions.json)。

| 样本 | 时间（秒） | 候选 | 窗内双向唯一连接 IoU |
| --- | ---: | --- | ---: |
| 530 | 53.003 | C0 | 起点 |
| 531 | 53.103 | C0 | 0.899 |
| 532 | 53.203 | C0 | 0.863 |
| 533 | 53.303 | C0 | 0.774 |

独立建轨只用上述四帧的检测框，原短轨 IoU 与排他差值均不变。四点之间六组全身 HSV 距离为 0.0836–0.2085，低于原数值门槛 0.42，能证明这四个检测框的外观彼此相近。它们都是候选点，不能充当原门槛所需的两个近邻冻结 B 参考。四点各自 ±1.2 秒内均无冻结 B 分配，最近的前后冻结 B 分配分别在样本 447（44.711 秒）及 556（55.606 秒）。

窗口边界的 529→530、533→534 均能连出 C0 的几何连接，IoU 分别为 0.808、0.739，说明需要显式切断边界。534 没有达到检测门槛的脸。冻结全局匿名轨迹 12 的 B 锚点始于样本 556，4 号锚点始于 957，两个身份分别有 141、37 个锚点，均在实验窗口外。短轨的几何连接可独立于全局轨迹 12 计算，但切断两端只能限制传播，不能补齐独立的冻结外观参考。

**拒绝固定四点映射。** 保留这四点的诊断证据，新增及覆盖均为 0。样本 529 和 534 只用于边界诊断，没有合并进短轨。诊断只读执行，退出 0，未输出任何可供渲染的映射。

## 53–55 秒断轨根因与人工核对候选（2026-11-25）

对片源 53.003–55.005 秒的 21 个冻结样本逐帧看片。该窗口五人冻结分配均为空。基于相邻检测框双向唯一匹配（IoU ≥ 0.40，第一、第二候选差 ≥ 0.12），四人各形成一条 21 点独立短轨。蓝外套舞者在检测框重叠时断成 8 点和 13 点两段，样本 537→538 不自动接线。以下为由片头服装与原画面交叉核对得到的人工候选，供逐帧回查。

| 片头编号 | 服装 / 短轨 | 54.204 秒（样本 542）候选 | 55.005 秒（样本 550）候选 | 原匿名轨迹 | 可用脸 / 达门槛且同号 |
| --- | --- | --- | --- | --- | ---: |
| 1 | 白外套、棕短裤 / S2 | C1 | C1 | 5 | 2 / 2 |
| 2（B） | 深色无袖、深蓝短裙 / S1 | C0 | C0 | 12 | 11 / 7 |
| 3 | 蓝外套、白裙 / S4、S28 | C4 | C4 | 9 | 1 / 1 |
| 4 | 白衣、浅绿短裤 / S5 | C2 | C2 | 13 | 2 / 1 |
| 5 | 白色印花衣、黑长裤 / S3 | C3 | C3 | 10 | 0 / 0 |

174 个候选检测框的逐样本记录包含匿名轨迹、冻结归属、脸框归属与人脸是否达到原门槛。YuNet 0.90 门槛下收到 20 个脸检测，16 个唯一归属、4 个落入重叠框（样本 541、543 两次、546），尺寸或画面边缘门槛拒绝 0 个。534、535、545、548 整帧没有通过检测门槛的脸。16 个可用脸中，5 个未达到身份或分差门槛。编号 5 多数样本背向或头发挡脸，身体短轨持续存在，但没有脸证。样本 543 的两个重叠归属分别是 C1/C6 和 C3/C6；不能用被拒绝的脸为任何框补票。

五条原匿名轨迹均来自冻结锚点的跨时段冲突，五条同时争用次数均为 0。按片头编号，轨迹 5 的锚点支持 3/2/1 号各 233/23/129 个，轨迹 9 支持 5/3 号各 179/136 个，轨迹 10 支持 3/5 号各 46/258 个，轨迹 12 支持 2/4 号各 141/37 个，轨迹 13 支持 4/3 号各 225/39 个。逐条来源见证据 JSON 的 `anchorConflicts` 和 `trackSources`。这些是同一匿名编号在不同时间碰到不同身份锚点，无法仅由计数判定某个锚点标错。

B 在 530–533 连续四个样本达到原人脸门槛，536、538–540 的可用脸未过身份或分差门槛。短轨能在 B 几次转身时维持人体框连续，支持作为补充证据，但窗口内没有冻结锚点，五条匿名轨迹已有冲突，而且相邻框连续本身无法验证身份。其余四人未得到 B 这一级别的多帧脸证。仍按首轮门槛运行，44–56 秒新增 0、原映射覆盖 0，未交付新映射固定版。

产物为 [21 帧逐样本证据](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55/decisions.json)（SHA-256 `568b3eea95b340d6caa32badb4d086a09b56ab9a67a99c128cc36b04b91edbcf`）和 [54.2–54.5 秒人工核对图](/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55/samples-04.jpg)。同目录六张图覆盖 21 帧，标签 C 是冻结检测候选下标，S 是本轮独立短轨编号。诊断入口 `tests/multimodel_tracking/diagnose_face_gap.py` 读取同一 r16 bundle 和同一模型版本，退出 0。观察回调只导出状态和编号，未写出脸部裁剪、向量或分数。首轮 SHA 对应首轮记录，当前诊断版仅增加观测接口和证据输出。

## YuNet + SFace 断轨回测（2026-11-25）

本地 CPU 实验已运行。44–56 秒覆盖 120 个冻结样本，开启前后均为 71 个原分配、529 个缺点。新增 0 点，覆盖原分配 0 次。窗口内的留出锚点提供了少量人脸识别对照，当前没有可交给渲染组试渲染的新增点。

| 片头编号（内部 ID） | 冻结已分配 / 缺点 | 新增 | 冲突轨迹拒绝 | 留出锚点：正确 / 错配 / 弃权 / 无可用脸 |
| --- | ---: | ---: | ---: | ---: |
| 1（0） | 18 / 102 | 0 | 382 | 0 / 0 / 1 / 2 |
| 2（1，B） | 12 / 108 | 0 | 402 | 无留出锚点 |
| 3（2） | 15 / 105 | 0 | 393 | 2 / 0 / 0 / 1 |
| 4（3） | 11 / 109 | 0 | 404 | 0 / 0 / 0 / 2 |
| 5（4） | 15 / 105 | 0 | 380 | 0 / 0 / 1 / 2 |

拒绝数按候选与成员的配对计数。另有 4,079 个配对因无有效轨迹拒绝，74 个因检测框已被占用拒绝，55 个因轨迹不支持该成员的排他归属拒绝。最终只有编号 3 的两个留出锚点得出人脸判定，均与锚点一致。其余九个锚点因缺少可用脸或分数不足而未得出判定。错配清单为空，证据仅覆盖这两个可判定的留出锚点。没有新增点可进行逐点人工错人核查。

参考人脸仅从同一源视频、窗口外冻结锚点抽取，五人的有效参考分别为 12 / 11 / 29 / 15 / 18。实验只考虑未分配成员和未占用检测框，拒绝缺失轨迹及冻结分配冲突。通过条件包括排他的脸框归属、至少三个参考帧支持、对其他四人保留分数差、至少两个同轨迹的近邻全身外观相符，以及同轨迹至少三个邻近样本通过。全身外观使用人体框内 HSV 直方图。脸部裁剪、特征向量和相似度均在进程内处理，输出只含判定计数、冻结证据哈希和稀疏映射记录。

渲染对接入口为 `tests/multimodel_tracking/face_gap_replay.py` 的 `replay(bundle, models, start, end, enabled=False)`。默认关闭且直接返回空 `additions`。开启后应以返回的 `actualMappingsSha256` 指定底图，按 `sample` 和字符串 `member` 消费 `candidate`，写入副本之前再次检查成员为空、候选框未被占用，并将新增样本作为推断点传入。同一返回记录还提供 `time`、`track`、`anchorSamples`、`bodySamples`。本轮只执行跟踪回测。

模型来自 OpenCV Zoo 修订 `48b10fa505aeb51fbd127fc60a5c660040e823b7`，本机 OpenCV 4.11.0 CPU 已实际加载并推理。权重和上游许可证保存于 Git 忽略目录 `.local-ai/face-zoo-48b10fa/`。

| 名称 | 版本及目录许可证 | SHA-256 |
| --- | --- | --- |
| `yunet.onnx` | [YuNet 2023mar，MIT](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet) | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` |
| `sface.onnx` | [SFace 2021dec FP32，Apache-2.0](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface) | `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` |
| 回测入口 | 本轮脚本 | `c3a78d2c7caaf3f39680d5e6f09871567b54ffe162e526e93f4d4ea50272f230` |
| r16 实际映射 | 冻结底图 | `40e5901465f2dd85c975609b45da87f3d210344f20138b5dce8b14d14803286f` |

两条命令均退出 0。关分支用不存在的输入路径确认无需读取视频或模型，开分支使用实际 r16 产物。

```sh
rtk proxy .local-ai/venv/bin/python -B tests/multimodel_tracking/face_gap_replay.py /nonexistent /nonexistent
rtk proxy .local-ai/venv/bin/python -B tests/multimodel_tracking/face_gap_replay.py /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16 .local-ai/face-zoo-48b10fa --enable-face-reconnect
```

## r16 实际采用映射复核（2026-11-24，最新交接）

**结果：实际映射及追溯核对通过，未发现本次检查范围内的问题。** 本次读取 `full-regression-r16/actual-mappings.json`，不是重复候选投影。只读检查渲染组 runner 源码确认：它在 `runpy.run_path` 成功执行冻结渲染 CLI 后，从返回 globals 的 maps、anchors、samples、added 写出该证据；未修改生产代码或渲染组文件。

新增本组可复跑诊断，实际执行：

```sh
rtk proxy .local-ai/venv/bin/python -B tests/multimodel_tracking/check_actual_mappings.py /Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15/full-regression-r16
```

退出 0，约 0.197 秒；1 次实际证据诊断，0 失败。检查结果：

- 1787 点实际 maps 的五人成员计数为 962 / 1002 / 936 / 946 / 919。原基线分配全部保留，换框/丢失 0，重复占用 0，所有候选索引合法。
- 实际差异严格只有成员 1/B 在 288–347 新增 60 点，且与 actual-mappings、视频 receipt 的 addedSamples 完全相同。逐点重新调用冻结安全入口，均通过固定缺口预筛选；实际 receipt preflight 与完整 replay/anchors 重新计算结果一致，12 条冲突未推广为新身份。
- actual anchors 与更新后的冻结 anchors 逐项相等，变化 0；所有 anchors 指定的成员分配均保留。1787 条实际传给渲染的 samples 与 actual maps 对应的 detection box/time 逐项相等，没有用另一个重建样本替代实际证据。
- 原基线 inferred 为 283；实际为 343，准确新增这 60 点且无原标记丢失。**相对已认可 r15 的 combined inferred_times 完全不变**。不能把“inferred 不变”误写成相对 r10 仍为 283。
- 视频 receipt 的 **131 项**代码/源视频/检测/anchors/补丁/replay/蒙版哈希全部重新计算吻合，并逐项匹配父目录 r15 receipt 冻结清单。131 是本次全片渲染 receipt 项数，不冒充 r15 全清单 133 项。
- validation 的 5 项产物哈希全部吻合（actual mappings、geometry、preflight、视频 receipt、视频）；实际 argv 与 renderInvocation 一致，记录 renderExit=0。实际映射的 script/receipt/source 哈希、视频 receipt 的 videoSha256，以及 runnerSha256 均与磁盘文件吻合，形成冻结代码 → 成功运行记录 → 实际映射/receipt → 视频的关联。

关键 SHA-256：

| 文件 | SHA-256 |
|---|---|
| actual-mappings.json | 40e5901465f2dd85c975609b45da87f3d210344f20138b5dce8b14d14803286f |
| B-fixed-gap-r16.json | e64d256c2a89b59425ec12b99cc4f49246f338adfc986b0009cf4ef1955b4f81 |
| B-fixed-gap-r16.mp4 | e0123fbc3f8525373d2ac0a33f243e94c0b2c6c0144a9ebe264b15a32cf02682 |
| scripts/render-combined-trial.py | b5e306adccd6f7dbdfa48c36a1fb16efbd9914976b11f8b55e98865df5d5a9ad |
| tests/multimodel_render/run_full_regression.py | 0102e87321f0b93a8042ad8e707368c4ce96f7fe940a18d805ac53e695c4cb18 |
| tests/multimodel_tracking/check_actual_mappings.py | 227a9482364259f7ffecf65543c60ff22b12f54c27b40cd432f966a4f61e3f63 |

**限制 / Next：** 哈希和实际样本一致不证明画面中身份正确，也不证明裁切平滑。geometry 内容和 crop-history-diagnosis 的视觉影响交渲染/独立验收组判定；本组仅核对 geometry 文件哈希，未重新计算相机几何或解码视频。只证明当前 B 全片运行中五人底层映射保留，不宣称已有五人成片。全片人工观看、12 条锚点冲突源片裁决及切镜门禁仍未完成。交总控与独立审核接续验收，不自动扩大新缺口范围。

## 全片回归轻量复跑（2026-11-24，当前交接）

**结果：只读映射诊断通过，等待总控通知实际渲染映射就绪。** 本轮仅验证已认可 r15 固定 B 缺口增量，不推广其他匿名轨迹或新缺口；只更新本报告。

实际命令（本机 macOS / `.local-ai/venv/bin/python`）：

```sh
rtk proxy .local-ai/venv/bin/python -B tests/multimodel_tracking/check_full_regression.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb tests/multimodel_tracking/four-way-gap-preflight.json
rtk proxy git diff --check
```

两条均退出 0。诊断耗时约 0.233 秒，1 次真实输入诊断、3 组映射投影、28270 次拒绝探针，0 失败；未重复运行 19 项单元测试。

1787 个采样点：五人原分配计数 962 / 942 / 936 / 946 / 919；三个候选方案均只在 288–347 新增 B 的 60 点，投影后为 962 / 1002 / 936 / 946 / 919。原映射丢失或换框 0，重复占用 0，冻结 anchors 均保留。12 条冲突仍为 [3,5,8,9,10,12,13,26,23,27,28,29]，5654 次候选出现 × 5 成员全部拒绝且保持原映射。

本次实际 SHA-256：诊断脚本 `fb604b370780b07eef50a7e7adcd3a20f7fbe11e77d9608e19dec5fddfc8c757`；审计生产脚本 `4c4c17e1e5af21bbf0f73577ac9618a84b4c6f10621236438bd7013db80bd1a5`；候选对照 `4b6d918892d0ad801fc6cdd5c1d868d711719682938f45e6c89d464dd990df64`；full replay `9d3df3f93699c4d1145f6698455a63dde237850f0c1e7bb693e0a5883b91027f`。输出的其余 paths、observations、anchors、两份补丁、short replay 哈希均与下方冻结表相同；运行前后全部 10 项文件哈希一致。

**限制与下一步：** 以上仍是冻结报告的内存映射投影，不是实际全片渲染所采用映射的验证，也不是视觉身份裁决。实际产物就绪后，按总控提供的 receipt/采用映射核对；目前未运行编码、MPS、上传、部署或 Git 发布。保留 dirty、原媒体及全部历史证据，生产代码不变。

## 全片回归准备（2026-11-20，历史准备记录）

**Task / Result：映射层只读预检通过，生产代码继续冻结。** 已核对蓝本、状态及登记中的最新授权：用户认可的是 27–36 秒 r15 短片，不等于全片或 Stage 验收。新增本组只读诊断 `tests/multimodel_tracking/check_full_regression.py`，未修改跟踪或渲染生产脚本，未运行模型、编码、上传或 Git 发布。

**Completed：** 以 paths baseline 依次应用 early-reentry 与 quality-offline 的 allMemberChanges 重建原映射；补丁 before 必须匹配。1787 点五人原分配计数如下，所有原映射及更新后冻结 anchors 都通过候选索引合法性、成员范围及逐点排他检查。

| 成员 ID | 原分配点数 | 各候选方案投影后点数 |
|---|---:|---:|
| 0 | 962 | 962 |
| 1（B） | 942 | 1002 |
| 2 | 936 | 936 |
| 3 | 946 | 946 |
| 4 | 919 | 919 |

对冻结 four-way-gap-preflight.json 三个方案分别在内存副本应用 288–347 的 60 点 B 增量：原映射丢失/换框均 0，重复候选占用均 0，全部冻结 anchors 保留。**这里是对已冻结候选报告的映射投影，不是新全片实际渲染产物或全片正确身份真值。** 不重新推断未填补区间，不将 29 条有锚点轨迹或其中单身份轨迹提升为整轨可信。

**12 条冲突隔离：** 现场重新审计同一次全片 replay 和更新 anchors，得到 [3,5,8,9,10,12,13,26,23,27,28,29]。短 replay 仍需与全片前 360 点完全相同。每条冲突轨迹的每次候选出现对五个成员调用 screen_candidate：5654×5=28270 次全部 reject，返回原分配副本且不产生新锁人。不得为“隔离冲突”删除已有基线映射；冲突隔离约束的是新增候选，不裁定哪个冻结锚点正确。通用全片补轨未实现，固定 B 缺口以外不得复用 pending 作接受结论；需要源片裁决后才能讨论安全分段。

**Verification / 可执行命令：** 已在本机 `.local-ai/venv/bin/python` 运行下列第一条，退出 0；这是 1 次真实输入映射诊断，包含 3 组投影及 28270 次拒绝探针，不冒充 28270 个独立单元测试。程序只输出 JSON 到 stdout，不写输入或媒体；输出含全部输入/代码 SHA-256，并检查运行前后哈希一致。

```sh
rtk proxy .local-ai/venv/bin/python -B tests/multimodel_tracking/check_full_regression.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb tests/multimodel_tracking/four-way-gap-preflight.json
```

诊断脚本 SHA-256：`fb604b370780b07eef50a7e7adcd3a20f7fbe11e77d9608e19dec5fddfc8c757`。审计生产脚本仍为 `4c4c17e1e5af21bbf0f73577ac9618a84b4c6f10621236438bd7013db80bd1a5`，其他诊断输入哈希与下方冻结记录一致。退出非零意味着补丁前置条件、输入长度/前缀、锚点保留、候选合法性、排他、原映射保留或拒绝隔离至少一项不通过。

回归执行者需要复跑既有单元门禁时使用（本次未重复运行，最近记录为 19/19）：

```sh
rtk proxy .local-ai/venv/bin/python -B -m unittest discover -s tests/multimodel_tracking -v
```

**尚缺输入 / Risks：**

1. 新的同参数全片实际输出及 receipt/实际采用映射或可复算的轨迹记录；当前检查消费冻结候选报告，不能证实未来渲染器使用了相同五人映射。现有 render-combined-trial.py 的 samples/member_code 固定为成员 1/B，不能直接命令行导出其余四人；五人全片输出入口需总控另行分配，当前不修改冻结代码。
2. 五人全片逐区间人工身份/可辨认时长及取景检查记录，包含交叉、完全遮挡、出入画、切镜、头脚、尺度变化。现有 anchors 与 paths 不是全片视觉真值；用户短片认可不填补这些数据。
3. 12 条冲突的源片裁决与区间边界，以及切镜标注/检测验证。未裁决前仍拒绝冲突轨迹新增候选，不能用多数身份或运动连续性强行补轨。
4. 渲染组同参数全片基线/候选的资源计划与实际授权；MPS 和重渲染尚未授予。全片解码、音画同步由渲染/验收组执行；当前源片无音轨，音轨保留仍缺带音轨样本。

**Documentation / Next：** 仅新增诊断与更新本报告；共享状态由总控维护。交独立验收组复跑此命令，渲染组提供实际全片映射/receipt 后再核对真实输出，保持 12 条冲突隔离，不推进盲测或产品接入。

## 中断恢复复核（2026-11-19）

**状态：无冻结漂移，保持 R2 代码和接口不变，等待独立最终复审。** 已重新读取蓝本、登记表和本报告；当前仅恢复第 2 步闭环，未扩展第 3 步。此次只更新本报告，保留全部 dirty、旧证据和媒体。

- **Verification：** `rtk proxy .local-ai/venv/bin/python -B -m unittest discover -s tests/multimodel_tracking -v`，退出 0，19 tests / 2.302s，0 failures/errors。
- **冻结核对：** 通过 `rtk proxy .local-ai/venv/bin/python -B -c ...` 只读解析本报告哈希表（同一文件采用最新表中首次记录），逐个 SHA-256 核对 15 个代码、测试、输入和证据文件，全部相同；120 张蒙版 manifest 也与 R2 记录相同。脚本同时断言短 replay 长度为 360 且等于全片前缀，并断言旧新四组 summary 和去掉 rejections 后的 60 行完全一致；退出 0。未重跑真实比较 CLI，因代码、全部已列输入及产物均无漂移，直接核对现存真实证据足以支持此次恢复检查。
- **实际证据：** baseline=0/60，C-BIoU/SAM/combined=60/60，冻结参考不一致 0，332–335 仍为机器参考未标注。旧报告和新预筛选报告均保留；代码哈希仍为下方 R2 表中的 `4c4c17…` / `bdb4b4…`。
- **工作区检查：** `rtk proxy git status --short` 退出 0，既有共享文档修改、脚本和 tests 未跟踪状态保留；`rtk proxy git diff --check` 退出 0。未据此宣称未跟踪文件已被 diff 检查覆盖，语法与行为由上述 19 项测试验证。
- **Risks / Next：** 等待独立审核的具体反馈；当前无须修改接口或补丁。渲染组恢复和其最终冻结状态由对应组报告。本次未执行 MPS、重渲染、视觉裁决、全片回归、盲测或 Git 发布；既有固定片段及切镜限制继续有效。

## R2 修订：当前冻结交接

**结果：拒绝门禁已接入 compare-gap-models.py 的真实候选生成入口；19 项测试通过，真实四组结果与旧报告一致。等待独立复审。** 下方“首轮历史记录”仅记录首轮状态，其“尚未接入”描述不再适用于比较入口；渲染入口由渲染组负责，本组未修改。

### Task / Completed

范围仍是第 2 步固定 B 缺口 288–347，不涉及第 3 步全片补轨。新增可复用 `load_frozen_anchors`、`preflight_gap`、`preflight_candidate`，比较脚本实际调用全部三者后才生成 C-BIoU、SAM 与组合候选。

- 从 anchors.json 加载 baseline 并应用 early-reentry-continuity-full.json 的 anchorChanges，补丁 before 不匹配直接错误。
- 必须有完整的 360 点 short replay，且逐行（包含 frame/time/candidate/track_id）等于 full replay 前缀；否则 ValueError，不生成输出。冲突集合现场从该 full replay 与更新后的 anchors 计算，不信任外部旧审计或混用不同运行的 track ID。
- 两端 287/348 的成员 `1` 锚点缺失、候选被两个成员占用、未分配 track、两端 track 不同、目标 track 存在多身份锚点冲突：gap reject，三个新增模型列均为空，原 baseline 保留。
- 每个候选还需通过原 native 分配与冻结 anchor 分配的排他检查，以及冲突/负 track ID 检查。reject 无法进入任何模型候选；已有目标不覆盖。其余仅 pending，继续原局部 C-BIoU 对应关系/唯一候选、双向蒙版 .8 一致性/.8 覆盖和 .35 检测置信门槛。SAM 候选现在也受匿名轨迹冲突预筛选，并非完全独立于匿名轨迹的纯 SAM 实验。
- 真实 preflight：prefixSamplesVerified=360，identity=1，conflictingTracks=[3,5,8,9,10,12,13,26,23,27,28,29]，decision=pending。报告各行增加 rejections，顶层增加 preflight，旧字段保留。

### 可复用调用方法（供渲染组）

```python
import json
import runpy
from pathlib import Path

api = runpy.run_path(str(repo / 'scripts/audit-track-identities.py'))
anchors = api['load_frozen_anchors'](run)
short_rows = json.loads((experiment / 'cbiou-replay-36s.json').read_text())['rows']
full_rows = json.loads((experiment / 'cbiou-replay-full.json').read_text())['rows']
gap = api['preflight_gap'](anchors, short_rows, full_rows)
# i 只允许 288..347，native[i] 是最终原始分配，j 是当前检测候选索引。
decision = api['preflight_candidate'](gap, native[i], anchors[i], short_rows[i], j)
if decision['decision'] == 'reject':
    # 不写入候选；保留 native[i]，记录 decision['reason']。
    pass
else:
    # pending 不是接受。仍需该入口已有的局部模型/双向证据与唯一候选检查。
    pass
```

所有函数只读，`decision['assignments']` 是原分配副本，不包含新分配。`preflight_gap` 的 ValueError 不能捕获后继续渲染新增候选。`preflight_candidate` 对范围外 frame 返回 outside_fixed_gap；成员固定为 `1`，没有通用成员/切镜功能。切勿把 gap pending 或任意非 reject 字段直接当作身份可信证明。

### Verification

2026-11-19，本机 macOS，`.local-ai/venv/bin/python` 3.11.15、OpenCV 4.11.0。无模型推理、MPS、重渲染或新增依赖。

```sh
rtk proxy .local-ai/venv/bin/python -B -m unittest discover -s tests/multimodel_tracking -p test_compare_preflight_cli.py -v
rtk proxy .local-ai/venv/bin/python -B -m unittest discover -s tests/multimodel_tracking -v
rtk proxy .local-ai/venv/bin/python -B scripts/compare-gap-models.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb tests/multimodel_tracking/four-way-gap-preflight.json
rtk proxy git diff --check
```

首次新增 CLI 测试（旧实现）6 项失败，退出 1：旧代码从 native 而非冻结 anchors 索引端点，KeyError；未执行正确的拒绝协议。实施后 16 项通过；再增加端点争用、未分配、保留已有目标测试，最终 **19 项通过、0 失败，退出 0，2.146 秒**，其中 9 项启动实际 CLI 的合成案例。合成拒绝场景不提供蒙版，正确拒绝在加载蒙版前发生。prefix 错配子进程非零退出且无输出文件（这是预期安全行为）。

真实四组命令退出 0（约 0.70 秒），旧 four-way-gap.json 保留。新产物 `tests/multimodel_tracking/four-way-gap-preflight.json`：baseline=0/60，C-BIoU/SAM/combined=60/60，参考不一致 0；冻结参考仍有 332–335 四点未标注，不把历史人工查看转成机器真值。另以 python3 -B -c 对比旧新 summary 及移除新增 rejections 后的 60 行，两个 assert 均通过，输出 Old/new summary and 60 rows identical，退出 0。git diff --check 退出 0。复跑真实 CLI 必须使用新输出文件名，exclusive create 不覆盖旧证据。

当前 SHA-256（P 定义见首轮表）：

| 文件 | SHA-256 |
|---|---|
| scripts/audit-track-identities.py | 4c4c17e1e5af21bbf0f73577ac9618a84b4c6f10621236438bd7013db80bd1a5 |
| scripts/compare-gap-models.py | bdb4b46535c647d8fe97980334619871c0474b0cf1108ee8298a3ecab7f81d58 |
| tests/multimodel_tracking/test_compare_preflight_cli.py | 0f4ea06f0ed4b9863e8663977cc44fd34a330e44874acf70857dadff7d1cc7c2 |
| tests/multimodel_tracking/test_identity_audit.py | 0679cdac7cc17e3b1153b105578cf0eb59f9307fdc95036bbe768e9791e42694 |
| tests/multimodel_tracking/four-way-gap-preflight.json | 4b6d918892d0ad801fc6cdd5c1d868d711719682938f45e6c89d464dd990df64 |
| P/four-way-gap.json（旧，保留） | db2a4166b042dfd6bf5709d0b67849040f5d7d8a170c4efc80e590d4a4ab62e7 |
| P/cbiou-replay-36s.json | 0ecc60b5232e4641534d5b6ef3da9772d9275f21776138f8f3ce40a0d57138e2 |
| P/new-baseline-20261104-run1/observations.json | 8943377c5360693417607f4d457bfe29ad154bd448570454d0a73c425c310ee1 |
| P/new-baseline-20261104-run1/paths.json | 8dfa2f7c999fd31094c47f65b4f566d658b564bbc8083f1f9d3bb4a084805f94 |
| P/new-baseline-20261104-run1/quality-offline-gap-fill.json | 4c8689cd8d3258139d83d552c18effda0583b2f641fe1c220c1cc74a92062a77 |

full replay、anchors、anchor patch 的哈希沿用首轮表中的冻结输入。120 个输入蒙版的 manifest SHA-256 为 `cbe51c7c5a4b43ec0442e088258a51f78d0126ed37bc741c168375f195cdd6fe`：按 forward、reverse 顺序各取 288..347 的五位 PNG 文件名，生成 `(相对 sam-gap-run1 路径, 文件 SHA-256)` 列表，用 `json.dumps(entries,separators=(',',':')).encode()` 取 SHA-256；只读计算退出 0。

### Documentation / Risks / Next

仅本报告更新；共享状态由总控维护。**切镜支持未实现**，只可用于既定冻结片段，不宣称任何新视频或任意缺口通过。单身份轨迹和 pending 都不代表整轨可信。原渲染代码是否接入由渲染组单独验证，本组不声称已保护成片入口。没有视觉错人裁决、动态验收、全片补轨或盲测；19 项通过仅证明此拒绝入口及已有单元范围。冻结上述代码和新证据，交独立复审；未 commit/push。

---

## 首轮历史记录（以下哈希和未接入描述对应首轮）

## Task

第 2 步轻量核对完成，代码冻结等待独立审核。仅修改分配的审计脚本、tests/multimodel_tracking/ 和本报告。未修改共享状态、模型、原始轨迹、媒体或 owner worktree，未 commit/push、上传、部署、运行 MPS。

## Completed

真实冻结输入复算得到 1787 个采样点、29 条有锚点匿名轨迹、12 条多身份锚点冲突。12 条的 counts 与 observations 均与历史审计逐项相同。这是冻结锚点间的不一致，不是已视觉证明错人；也不能据多数锚点判定哪个身份正确。

| track | 冻结锚点成员:次数 | 相邻锚点身份变化数 | 首末锚点时间（秒） |
|---|---|---:|---|
| 3 | 0:280, 3:14 | 2 | 0.000–44.811 |
| 5 | 2:233, 1:23, 0:129 | 3 | 11.411–82.015 |
| 8 | 3:188, 0:11 | 2 | 13.513–44.711 |
| 9 | 4:179, 2:136 | 1 | 21.305–71.805 |
| 10 | 2:46, 4:258 | 1 | 37.604–98.715 |
| 12 | 1:141, 3:37 | 1 | 55.606–99.616 |
| 13 | 3:225, 2:39 | 1 | 55.706–101.401 |
| 26 | 1:141, 4:63, 2:13 | 2 | 129.613–174.808 |
| 23 | 3:129, 1:32 | 1 | 132.015–160.110 |
| 27 | 2:118, 3:71, 0:36, 4:15 | 3 | 133.216–174.908 |
| 28 | 0:171, 3:14 | 1 | 134.401–165.816 |
| 29 | 4:4, 2:98 | 1 | 146.313–166.216 |

全部分类为 sequential_anchor_disagreement；simultaneous_anchor_contention 为 0。变化数只描述相邻已观察锚点的标签变化，不定位实际身份切换时刻；首末时间也不表示整个区间均错误。

审计脚本现在可导入，保留原 CLI 和旧报告字段，增加分类及只读预筛选。负 track_id（实际存在 -1）不计为身份轨迹。帧错位、数组长度不一致、重复候选、同帧重复正 track_id 会明确报错。

`screen_candidate` 是可调用、经测试的只读门禁：冲突轨迹 → conflicting_frozen_anchors；未分配 → unassigned_track；目标已有分配 → target_already_assigned；候选已占用 → candidate_already_owned。其他情况仅 pending/requires_bidirectional_identity_and_scene_validation，不返回接受或新增锁人。返回原分配的副本，绝不删改原分配。

真实全片报告对 12 条冲突轨迹的 **5654 次候选出现**执行拒绝预筛选，新增分配 0、原分配变化 0。5654 是轨迹-采样点计数，不是不同视频帧数，也不是错误帧数。此处原分配是冻结 anchor 映射；没有重写或验证全部产品路径。

## Verification

环境：本机 macOS、系统 python3（测试错误输出标识为 Python 3.14），标准库，无新增依赖。所有 shell 命令经 RTK proxy。

实际命令及结果：

```sh
rtk proxy python3 -B -m unittest discover -s tests/multimodel_tracking -v
```

先写测试后的首次运行退出 2：旧脚本导入触发 argparse，0 项实际测试执行。实施后同命令退出 0，10 tests，0 failures/errors；覆盖顺序冲突、同帧争用、负 ID、数组错位、帧错位、冲突保留原分配、候选占用、目标已锁定、非冲突仍 pending、未分配拒绝。

实际真实输入命令（退出 0）：

```sh
rtk proxy python3 -B scripts/audit-track-identities.py /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb/new-baseline-20261104-run1 /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb/cbiou-replay-full.json tests/multimodel_tracking/full-identity-audit.json
rtk proxy git diff --check
```

diff 检查退出 0；不将其视为未跟踪文件的语法测试。CLI 用 exclusive create 保留已有证据，复跑请换一个尚不存在的输出文件名，例如 tests/multimodel_tracking/full-identity-audit-review.json，不能覆盖历史产物。

另执行 python3 -B -c 读取新旧 JSON，用 assert 对新报告每条冲突的 counts/observations 与历史文件逐项比较，打印 Historical evidence identical，退出 0。同次读取短片第 287 点 B 的候选，关联匿名 track 1。发现阶段 rg 搜索不存在的 tests 目录退出 2，随后在独占范围建立测试目录，不是测试失败。TokenSave 未返回相关符号，使用直接文件读取。

SHA-256（P = /Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb）：

| 文件 | SHA-256 |
|---|---|
| scripts/audit-track-identities.py | 630c34df32840459ce2982f027772df2502e179375a18bc1ccbdcbf5cf1c6d2b |
| tests/multimodel_tracking/test_identity_audit.py | 0679cdac7cc17e3b1153b105578cf0eb59f9307fdc95036bbe768e9791e42694 |
| tests/multimodel_tracking/full-identity-audit.json | 59d5d2d92828217f08fa1caef63dd618d0d02a9902bcdcb893826d117a61d447 |
| P/cbiou-replay-full.json | 9d3df3f93699c4d1145f6698455a63dde237850f0c1e7bb693e0a5883b91027f |
| P/cbiou-full-identity-audit.json | 0a3a5d7df3b0a6e14cb751999d39bf1df86e56dba226bd0fd6954c8df0181772 |
| P/new-baseline-20261104-run1/anchors.json | d12fe2b0bc1023ed8af85e0af0f9157c9b9211496942136fb6a6848009d00e7f |
| P/new-baseline-20261104-run1/early-reentry-continuity-full.json | 83940b284baf9ffc9b3c407c8fc7d8942fbcf7c31c7ee8c7d6dd01b384d63421 |

## Documentation

只更新本交接文档；共享蓝本、PROJECT_STATUS 和 KNOWN_ISSUES 由总控维护。完整逐点分类产物见 tests/multimodel_tracking/full-identity-audit.json。

## Risks

门禁**尚未接入实际补轨、compare-gap-models.py 或渲染入口**。现有比较脚本和历史成片不受它保护。当前实现是拒绝预筛选，不能声称全流程安全、自动覆盖率达标、全片身份通过或 Stage 完成。单身份轨迹不自动可信；冲突整轨拒绝会牺牲潜在正确覆盖，后续只有源片复核和明确的安全分段证据才能恢复。

未执行：视觉冲突裁决、源视频全片解码、模型重跑、四组蒙版比较重跑、动态成片检查、全片回归、盲测和性能基准。没有改在线 0.06 歧义阈值、三次连续确认或可信模板。

## Next

交独立验收复跑并校验哈希。可在第 2 步 compare-gap-models.py 做最小拒绝接入：从相同 replay 和冻结 anchors 现场计算冲突集合，生成 cbiou/combined 候选前调用拒绝预筛选，将 reject 候选输出为 None 并记录原因；pending 仍须经过原有两端一致、排他和蒙版检查，不能把 pending 当作自动接受凭据。短片 B 当前 track 1 不在本次全片冲突集合，预计该拒绝过滤不会减少该短片，但必须核对完整/短片 replay 前缀一致性并真实重跑，尚未验证兼容性。不宜盲目把不同 replay 的数字 track ID 混用。

这仅是待审核的第 2 步对照门禁接入方案，不是第 3 步全片补轨方案。当前代码冻结，等待审核/总控安排下一次修改；无资源或用户确认请求。
