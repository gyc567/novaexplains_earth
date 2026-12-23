# 猫糖尿病续集 Seg6 干声 v4 重配 QC

- 日期：2026-12-23（Asia/Shanghai）
- 依据文案：`script-draft-v4-rules.md`（Eric 2026-12-23 20:25 确认定稿）
- 方法：沿用 v3 干声 `build_voice.py` 的同一流程（edge-tts → 静音裁剪 top_db=32 + 15ms 淡入淡出 → 按语速调 TTS rate → 必要时 atempo ≤1.10 → Nova 仅在 F0 超出 180–198Hz 时做纯音高校准）
- 产物：纯干声，无 BGM、无回声、无电子处理、无 Dacey

## 声线

| 角色 | 声线 | 说明 |
|---|---|---|
| Nova（L16、L18） | edge-tts `en-US-JennyNeural` | 与 v3 相同 |
| 女主（L17） | edge-tts `en-US-AriaNeural` | **仍是临时占位（PLACEHOLDER_NOT_DOUBAO_VV），不是豆包 VV `multi_female_vv_v3_uranus_bigtts`**。为与 L01–L15 中女主各句保持一致而沿用。当前仍无火山语音连接器/凭证可用。 |

## 逐句实测

| 句 | 说话人 | 台词 | 词数 | 时长 | 词/秒 | F0 中位 pyin / 自相关 | 参数 | 结果 |
|---|---|---|---:|---:|---:|---|---|---|
| L16 | Nova | Back outside: keep cats lean and active. Remission isn't a cure. | 11 | 4.075s | 2.70 | 185.8 / 188.2 Hz | rate +18%，atempo 1.00，无变调 | PASS |
| L17 | 女主（Aria 占位） | Team Lean or Team Obese? | 5 | 1.664s | 3.00 | 239.6 / 238.8 Hz（占位，不适用 Nova 区间） | rate -15%，atempo 1.00 | PASS |
| L18 | Nova | Comment your team. Nova knows. Now you know too. Follow for the next micro-world. | 14 | 5.310s | 2.64 | 188.0 / 187.1 Hz | rate +28%，atempo 1.05，无变调 | PASS |

- 词数口径与 v3 相同（连字符词 micro-world 算 1 词）。
- **偏差说明（L18）**：原流程把 TTS rate 上限设为 +18%。L18 在 +18% 时裁剪后为 6.06s（2.31 词/秒），再加 atempo 1.10 也只有 2.54 词/秒，低于 2.6。因此把 TTS rate 提到 +28%，再加 atempo 1.05（≤1.10），达到 2.64 词/秒。只改了语速参数，音色和音高没做处理，F0 188.0Hz 在区间内。第一次生成的 +18%/atempo 1.10 版本（2.54 词/秒，不合格）保留在 `v4/superseded/`，未交付。

## 拼接

- 输出：`v4/cat-diabetes-dry-voice-full-v4.wav` / `.mp3`
- 做法：直接取原 v3 全片 wav 从开头到 L15 结束再加其后 0.30s 停顿（样本 0–1316714，54.863s），按 int16 原样拷贝；后面接新 L16、0.30s、新 L17、0.30s、新 L18。新三句乘以原全片的整体增益 1.2071（原片峰值归一到 -1dBFS 所用的系数），使响度与前 15 句一致。拼接后没有再次整体归一。
- 校验：v4 全片前 1316714 个样本与原 v3 全片逐样本相同 → L01–L15 未变。
- 句间停顿：L15→L16、L16→L17、L17→L18 均为 0.30s 数字静音。
- 接点：各接点前后 5ms 内最大幅度 ≤0.003，无爆音（每句首尾已有 15ms 淡入淡出）。
- v4 全片时长：**66.51s**（wav）；mp3 66.58s（含编码器填充）。原 v3 全片 65.77s。
- v4 全片 Nova 各句合并中位 F0：**184.7Hz**（PASS）；女主（Aria 占位）合并中位 F0：218.4Hz。

## 时间轴（v4 全片）

- L16：54.863–58.938s
- L17：59.238–60.902s
- L18：61.202–66.511s

## STT 核对（faster-whisper）

- L16：`Back outside, keep cats lean and active. Remission isn't a cure.`（small / base.en 一致）
- L17：small 模型 `Team Lean or Team Obese?`（一致）；base.en 听成 `Team Lane or Team OB?`，属小模型误差
- L18：`Comment your team. Nova knows. Now you know too. Follow for the next micro world.`（一致）

## 原文件

- 原 L01–L18、原全片 wav/mp3、manifest.json、qc-voice.md、storyboard.md、stt_check.json 共 42 个文件，生成前后 md5 全部一致（见 `originals-md5-before.txt`）。
- 未生成视频、未改首帧、未发布。

- Eric 2026-12-23 21:07 确认这版 v4 干声。
