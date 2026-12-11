# Trophy 灰帽舞者手动锚点直拍（v1 / v2）

`render-manual-solo-v1.py` 是生成 `Trophy-gray-cap-solo-v1/v2.mp4` 的原脚本，2026-12-09 由 Gary 从
`~/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/trophy-full-slot1/` 提供，按字节保持原样（SHA-256 `f71abdb767e28c17cdc634cbd6a6673a3f3f464f38b6dc8c879a14b8ca36dba5`）。v3 改动另起新文件，不覆盖本文件。

## 做法

- 输入：源视频（脚本假定 850×480、24fps、4484 帧、186.833 秒，带音轨）+ 锚点 CSV。
- 锚点 CSV：表头 `seconds,x`；`x` 是目标舞者在源画面中的横向中心像素（0–849），时间严格递增，须覆盖 ≤3 秒到 ≥183 秒。
- 用 PCHIP 插值得到每帧中心，固定 270×480 裁切（即源画面全高），只做横向移动；音轨原样复制。
- 没有尺度变化、没有平滑去抖、没有纵向移动。这正是 v3 要解决的。

## 锚点数据（不入库）

| 文件 | 行数 | SHA-256 | 位置 |
|---|---|---|---|
| `Trophy-gray-cap-solo-v1-anchors.csv` | 188 | `52aa0c6e…409937e` | Mac 原目录；项目文件 `uploads/hearth/` |
| `Trophy-gray-cap-solo-v2-anchors.csv` | 194 | `6b1a32d7…7b6a655` | 同上 |

同目录的 `validation.json` 不属于 v2：它描述的是 1390×1000、30fps、5605 帧的 `TRACK 1` 自动跟踪对照片，不能作为 v2 的校验记录。

## 复现

```bash
python render-manual-solo-v1.py <Trophy 源视频> Trophy-gray-cap-solo-v2-anchors.csv <新输出.mp4>
```

2026-12-09 在 Linux 用同规格合成视频（850×480、24fps、带音轨）+ v2 锚点实测：8.5 秒完成，输出 270×480、4484 帧，音轨保留，裁切横向范围 0..580。

## 对 v3 的直接影响

源画面只有 480 像素高，v2 已用满全高。“人物远时放大”只能靠放大低分辨率画面，清晰度会下降。若有更高分辨率的 Trophy 源（如 1080p），应先换源再做 v3。
