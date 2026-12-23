# 黑洞集续跑与发布包（2026-12-21 00:13 额度仍耗尽后备好）

## 状态（2026-12-21 00:13 CST 核对）
- 文案定稿（《掉进黑洞的4个时间清单表》，四门禁过）、首帧 ff1–ff6 用户已确认，身高量测 1.100–1.127 合格。
- 2026-12-21 00:13 试生成 Seg1：403 `video_daily_budget_exhausted`（"Your video limit for the last 7 days has been reached."，weekly 窗口）。`segments/` 为空，无半成品，续跑不会重复。
- 已备：`script-draft.md`、`chart-overlay.png`（4 时间表，720×1280 半透明面板占屏约 41%）+ `chart-overlay-preview.jpg`（叠 ff2 预览已验可读）、`subs.ass`（中英双字幕+标题前 3.5s；禁烧录「AI生成」标注，2026-12-23 已删 AI 样式/事件）、ff1–ff6.webp、`ff-sheet.jpg`、`make_overlay.py`。
- **队列先到先得**：浮萍集在先（cron `nova-duckweed-episode-resume` 每日约 09:58，segments 仍空）。黑洞集自动重试 cron `nova-blackhole-episode-resume` 每日约 10:58，且运行先查浮萍成片——浮萍未成片则静默跳过，不抢额度、不重复触发浮萍。

## 续跑步骤（额度恢复后原样执行）
1. 防重复：查本目录是否已有成片 `nova-blackhole*.mp4`，有则汇报并删 cron，不重生成；`segments/` 有部分段只补缺失段。
2. 队列：查 `../ep-duckweed/` 成片，浮萍未完成则静默结束等下一日（先到先得）。
3. 按 script-draft.md 六段 brief + ff1–ff6 首帧逐段生成 10s 竖屏段，参考顺序①1.12 标尺图 `../../assets/characters/nova-heroine-height-scale-1.12.webp` ②Nova 三视图 `alien-three-view.webp` ③女主三视图 `heroine-v4-three-view.webp` ④本段首帧；身高锚句 Nova=女主×1.12、高半个头、同一地面；原生英文逐字对话（见脚本各段台词）、生成时无字幕无 BGM 无水印。逐段中帧量测身高比 1.10–1.14、查脸/服装漂移/大黑块，偏差段自动重抽 1 次，仍偏差如实记录。
   - Seg1 台词：女主 "Nova, if I fall into a black hole, what do you see?" / Nova "Wrong question. You're doing it wrong. I never see you fall in. You freeze at the edge, forever."（地球夜空银河推镜）
   - Seg2–Seg6 台词与画面见 script-draft.md 逐段/逐秒表，不改词。
4. 组装约 60 秒成片 720×1280：Seg2 10–17s `chart-overlay.png` 半透明叠吸积盘（占屏≤65%、禁大黑块）、Seg6 表缩略回闪约 2s（可选，空白框残留必查）、`subs.ass` 中英双字幕、标题前 3.5s、禁烧录「AI生成」标注、Mixkit 候选二 `../../assets/audio/bgm-free-mixkit270.mp3` 音量 0.35、淡入 0.5s/58s 起淡出、整体 −16 LUFS；出原片 + 上传版（≤14MB）。抽帧 QC：字幕无溢出、表可截图读清、缩放链银河→吸积盘→视界→地球夜空。
5. 成片先发用户确认，**不自动发布**；确认后再走 Mac Ego Lite 发 TikTok @novaexplains_earth，勾平台「内容由AI生成」声明并确认开启（画面不烧录标注）、删文案文件名尾巴、防重复查账号。成功交付后删 cron `nova-blackhole-episode-resume`。
6. 中途额度再耗尽：保留已生成段，静默等下一日补齐，不报半成品。

## 发布文案（成片确认后用；2026-12-23 改大字问句+站队结尾）
封面：双人同框 + 黄白大字 `YOU FREEZE. I FALL?`（选封面帧时叠字，不烧进正片）；置顶评论草稿：`Team Freeze ❄️ or Team Fall 🕳️ — which clock do you believe?`
YOU FREEZE. I FALL? 👽 If you fall into a black hole, nobody outside ever sees you cross. 4 times, one fall: ~3 hours falling (NASA simulation), forever waiting outside (theory), 12.8 seconds after crossing, then microseconds. Sagittarius A*: 4.3 million Suns, 27,000 light-years away — measured. Screenshot the chart. Team Freeze or Team Fall? Comment your team 👇 #NovaExplainsEarth #science #blackhole #space

## 口径红线
- 质量 430 万太阳/距离 2.7 万光年/视界 2500 万公里为实测或同质量推算；3 小时/12.8 秒/微秒为 NASA 2024 模拟；冻结/永不越界为广义相对论理论。台词与表中已逐处标注，不说黑洞“吸”东西，意面化光丝化不恐怖化。
