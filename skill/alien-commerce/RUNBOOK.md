# Nova v4 操作手册

先读根目录 [RULES.md](../../RULES.md) 的角色、声音、双语、发布和成本要求，再读 [阶段评审](references/editorial-review.md)、[角色](references/character-card.md)、[场景](references/scene-card.md)、[动作](references/action-card.md)、[声音](references/voice-card.md)。本手册用于 Nova 科普集。旧带货脚本继续使用 alien_check.py --product。

## 新集从这里开始

以下命令在仓库根目录执行。将 E 换成本集路径，已有项目禁止覆盖。项目模板中空白字段就是本步要回答的问题。脚本草稿使用 [科普模板](templates/nova-script.md)，分镜使用 [白模模板](templates/storyboard.md)。

```sh
S=skill/alien-commerce
E=nova-tiktok/ep-example
mkdir -p "$E"
cp -n "$S/templates/project.json" "$E/project.json"
cp -n "$S/templates/nova-script.md" "$E/script-draft.md"
cp -n "$S/templates/storyboard.md" "$E/storyboard.md"
cp -n "$S/templates/metrics.csv" "$E/metrics.csv"
python3 "$S/scripts/gate_check.py" "$E/project.json" --next
```

先写 episode、title、heroine_profile（默认 v4，鹅集 next）、平台和本阶段 reviews。每步 evidence 同名字段写本地路径、量测结论或批准记录。确认必须来自用户原话，记录时间、范围和稿件版本。无授权不得将 confirmations 设为 true。脚本不会发布、生成或联网。

## 每步如何推进

- state 表示当前工作。无参数只查已经完成的阶段。--next 在内存预检下一步，--advance 在通过后写回一阶段并保存交付文件摘要。不要手填 done。技术通过仍需按评审表判断内容。
- topic → script 后写正文，完成评审和确认①才到 voice。干声和动态白模通过才到 firstframe，确认②才到 video。assembly 包括压制、双封面与发布文案预览，确认③才到 publish。平台实查并留回执再到 review，24h 复盘后到 done。7d 回访可后补。
- artifacts 用相对集目录的文件名。script_file 指向候选稿。voice 需 mix、timeline、storyboard、rough_cut。firstframe 需 frames（首帧联系表）。video 需 shot_qc（逐镜记录）。assembly 需 master 和各平台的 _upload、_cover、_copy（含置顶评论）。review 需 metrics。保留每版交付物，勿原位改动已归档版本。
- 受阻时保存 blocked_from 与 blocked_reason，state 改 blocked，解除后只恢复原步。返工先另存旧项目快照，回到最早受影响阶段，清除该步及后续 snapshots、受影响确认和过期 QC，保留未变素材。改封面退 assembly，改声音退 voice，改科学主张退 script。已发布的平台保留回执，禁止重发。旧项目只读诊断，续作时用新模板另建 project-v4.json，按证据逐步核回，禁止把旧 blocked 直接判作已发布。

## 专项工具

```sh
python3 "$S/scripts/alien_check.py" "$E/script-draft.md" --nova
python3 "$S/scripts/timeline.py" "$E/script-draft.md" "$E/voice/final.wav" > "$E/timeline-new.json"
python3 "$S/scripts/prompt_assemble.py" --project "$E/project.json" --scene 湖岸 --action 女主转向鹅群 --scale Macro --camera static --dialogue 'Do geese really never get cancer?'
python3 "$S/scripts/gate_check.py" "$E/project.json" --next
# 仅在当前阶段内容验收完成后执行
python3 "$S/scripts/gate_check.py" "$E/project.json" --advance
```

--nova 查实际对白，REVIEW 逐条修正，确属误报时在 reviews.script 增填 warning_review 写明依据。数字必须先写成英语读法。timeline 使用 voice/manifest.json 的 lines 数组（id、speaker、text、wav）和 pause_between_lines_s，wav 只取文件名，到 voice/lines 中找当前版。适用于逐句等间隔无重叠的 WAV 干声。总时长差超过 50ms 即停。manifest_duration_s 仅供对照，按实际 duration_s 和 lines 安排字幕、分镜、图表、音乐淡出并重看尾句。将 lines 的 wps 顺序填入 qc.speech_rate_wps。工具不判断声画内容是否同步。

身高记录示例为 {"frame":"ff4","ratio":1.181}，不可量时 ratio 为 null 并写 note。超差经授权后在 qc.height_waivers 填 {"ff4":{"ratio":1.181,"approval":"日期及原话"}}，不得通用豁免。publish 每平台填写 status（pending 附 record，live 附 url）、ai_declared 和 comment_status。执行 [发布 SOP](references/publish-sop.md)，审核中保留跟进项。

复盘 CSV 以模板列名为准。每个平台至少一行，集名填 episode，平台填 tiktok 或 douyin，观察窗口填 24h。写明主指标、数据出处和下次只改一项。若无法获取某项数据，指标值留空，在数据出处写明原因和尝试时间。

## 离线分镜试映

将 [shots.csv](templates/shots.csv) 复制到集目录，填每次切换的实测开始秒、草图文件名和可选的透明图表文件名。文件相对于 CSV 所在目录，必须按时间递增，从 0 开始，首十秒逐秒检查。下一行空 overlay 表示撤图。粗剪用已有草图或占位图即可，关键动作至少画出起止两态。

```sh
python3 "$S/scripts/rough_cut.py" "$E/timeline-new.json" "$E/voice/final.wav" "$E/shots.csv" "$E/rough-cut-v1.html"
```

本地打开 HTML，点播放器播放。正常模式显示临时英文对白与图表，静音隐藏对白和图表，只听隐藏画面。页面内嵌干声与图片，无需外部服务。每次换声音或镜头都生成新文件，artifacts.rough_cut 填对应 HTML。它只供试映节奏、信息量与动作设计，不能验收最终口型、运动连续性或双语排版。

## Nova v4 确定性工具链与注册表（2026-12-30 升级）

新集制作**禁止手写一次性 `.py` 临时脚本**；统一使用 `profiles/` 注册表与 `scripts/` 标准 CLI：

### 1. 注册表（`profiles/`）
- `profiles/heroines.json`：登记女主档案（`v4` 亚洲成熟、`next` 亚洲甜美、`western-mature` 欧美成熟 v2 + 1.12 标尺图，支持别名 `western-mature-cast-iron`）。`prompt_assemble.py` 与 `gate_check.py` 自动读取，无需打补丁。
- `profiles/voices.json`：默认声线为 `nova-hollie-emma`（Nova `en-GB-HollieNeural` + 女主 `en-US-EmmaMultilingualNeural`，原生零变调）；旧组合 `nova-jenny-aria`（189Hz + Aria）保留为历史档；另含 `audition_pool` 供试听。
- `profiles/genres.json`：支持 `science`（默认硬科普，三筛 ≥11）与 `satire`（讽刺反转娱乐集，豁免硬科普验证门禁，强制检查虚构娱乐声明，继续禁烧录 AI 标注）。

### 2. 标准 CLI 一览（`scripts/`）
- **建集初始化**：`python3 scripts/episode_init.py --out-dir nova-tiktok --episode ep-xxx --title "..." --heroine western-mature --voice-profile nova-hollie-emma --genre science`
- **前置剧本校验**：`python3 scripts/alien_check.py script-draft.md --nova --strict-v4 --genre science --opening-sfx-sec 0.5`（校验 0–3s 首问、≤15.25s 速查表亮出、中文 ≤16 字/行与 ≤4.2 字/秒、禁烧录 AI 标注）
- **声线试听样音**：`python3 scripts/voice_audition.py --out-dir voice/auditions --pair nova-hollie-emma`
- **全自动配音 + 时间轴 + 白模**：`python3 scripts/voice_studio.py script-draft.md --out-dir voice --voice-profile nova-hollie-emma --opening-sfx-sec 0.5 --gap-sec 0.32 --white-model`（自动调 `--rate` 贴合 2.60–3.10 wps 与 L01 ≤ 3.0s，标准化 -19.6 LUFS，产出 `manifest.json` / `storyboard.md` / `qc-voice.md`）
- **出图硬质检与留白补边**：
  - `python3 scripts/image_qc.py check <img.jpg> --mode turnaround|height-ref|firstframe|cover`
  - `python3 scripts/image_qc.py pad-turnaround <img.jpg> --out <padded.jpg> --scale 0.88`
- **后期工厂（速查表 / 双平台组装 / 封面）**：
  - 速查表：`python3 scripts/post_production.py cheat-sheet cheat-spec.json --out-dir assets`（强制英文版零中文、卡片占屏 ≤55%/≤65%）
  - 双平台组装：`python3 scripts/post_production.py assemble --segments-dir segments --dry-voice voice/dry-voice.wav --manifest voice/manifest.json --bgm bgm.mp3 --out-dir assembly --cheat-en assets/cheat-sheet-en.png --cheat-bi assets/cheat-sheet-bilingual.png`（2-pass -16 LUFS，自动出 TikTok 纯英文 + 抖音双语母版与 ≤14MB 上传版 + 5 张质检帧）
  - 封面工厂：`python3 scripts/post_production.py covers --bg firstframes/ff6.jpg --out-dir covers --title-en "..." --title-zh "..."`（英文封面零中文，自动生成抖音 3:4 / 4:3 裁切安全框预警图）
- **发布包打包与安全命令生成**：`python3 scripts/publish_pack.py --script script-draft.md --out-dir publish/package --episode xxx --tiktok-mp4 ... --douyin-mp4 ... --cover-en ... --cover-zh ...`（校验无文件名尾、TikTok 零中文、MP4 ≤14MB、生成 SHA256 清单与 Mac 串行同步 / `HTTP/1.1` 推库命令，不自动 git commit/push）

### 3. 反抽卡与图频强对齐门禁（配音后、生图前必跑，详见 `references/anti-gacha-playbook.md`）
- **生成镜头对齐契约（插在 `voice_studio.py` 与生图/生视频之间）**：
  `python3 scripts/shot_plan.py --script script-draft.md --manifest voice/manifest.json --out shot-spec.json --heroine western-mature --voice-profile nova-hollie-emma`
- **生图前硬门禁校验**：
  `python3 scripts/gate_check.py --shot-spec shot-spec.json --script script-draft.md`（拦 >3 拍、AI 渲染文字、漏道具、参考图 >4 张、左右互换、高失败物理未改写、抽卡超预算）
- **按契约导出对齐提示词**：
  `python3 scripts/prompt_assemble.py --shot-spec shot-spec.json --mode both`（自动注入 `must_show`、逐句秒数节拍、1.12x 身高与 `LEFT/RIGHT` 站位、有序 3–4 张参考栈与严格无字条款）
- **反抽卡硬预算与原位修图优先**：首帧每段 ≤ 2 次、视频每段 ≤ 1 次；80% 合格仅单处偏差时优先 `image_qc.py pad-turnaround` 或原位编辑（in-place edit），禁止盲目重抽；超预算须先记录 `retry_log` 并简化动作。
