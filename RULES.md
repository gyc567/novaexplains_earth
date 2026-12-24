# RULES — Nova 项目规则唯一入口（P0 写死，2026-12-23 同步）

> 本文件与 `skill/alien-commerce/RUNBOOK.md` 同源。任何 Agent 在本项目（/Users/jie/code/novaexplains_earth/）做 Nova 科普/外星人带货视频，**先读本文件**，再读 `skill/alien-commerce/references/` 下角色卡/场景卡/动作卡/声音卡。冲突时：用户当次指令 > 本 RULES/RUNBOOK > SKILL.md 旧章节 > 旧集 README/续跑包。不得临场换性别、换音色、换身高、换 BGM、加烧录标注。
> 豆包语音 key 在 Muse 安全存储（Secure Vault / custom.volcengine-speech 连接器），不在本项目文件里，禁止明文写入。

## 写死常量（机器校验，改须用户拍板+改校验器）

| 项 | 写死值 |
|---|---|
| 角色 | Nova=成年女性外星人；地球人=成年亚洲女性。禁止男性角色/男声 |
| 身高 | Nova=女主×1.12，容差 1.10–1.14，Nova 更高约半头；0.90 作废 |
| 参考顺序 | ①标尺图 nova-heroine-height-scale-1.12.webp ②alien-three-view.webp ③heroine-v4-three-view.webp ④本段首帧 |
| 地球人声 | edge-tts `en-US-AriaNeural` 原声，不变调。2026-12-24 Eric 定：以后人类女主都用猫糖尿病成片里的 Aria，不再用豆包 VV。参考样本 `assets/audio/voice/heroine-aria-reference.mp3` |
| Nova 声 | 原女声底座中位 189Hz，容差 180–198Hz；禁 Dacey/-2/-3.5 半音/回声电子音 |
| 语速 | 英文 2.6–3.1 词/秒逐句实测；中文 ≤4.2 字/秒 |
| BGM | 组装步才加：Mixkit 候选二 bgm-free-mixkit270.mp3，音量0.35，淡入0.5s，58s起淡出，整片-16 LUFS；生成段禁 BGM |
| AI 标注 | 禁烧录「AI生成」（任何位置/全程）；只勾平台「内容由AI生成」声明 |
| 收藏物 | 半透明叠主题/微观图，占屏≤65%，禁大黑块/空白框 |
| 确认点 | ①选题+文案 ②首帧 ③成片发布；未确认不进下一步、不自动发布 |
| 科学外壳 | 每集必套一种：排名（Top N）/数字对比（A vs B具体数字）/What-if（如果…会怎样）/争议裁决（X公平吗/谁对）；纯悖论讲解不合格，脚本开头声明外壳类型 |
| 封面大字问句 | 双人同框（1.12身高差）+黄白大字3–6词问句（占上半区，选封面帧叠字不烧进正片）；文案首行同问句 |
| 站队结尾 | 结尾二选一站队提问（Team X or Team Y?）+Comment your team+置顶评论草稿；纯知识陈述收尾不合格 |

## 八步门禁（每步过 gate_check 才进下一步）

1. **定题**：三锁（人群×场景×悖论/痛点）+三筛≥11；Nova 只地球/宇宙冷门奇观，非 AI 题材。
2. **文案**：反问0-3s→否定3-7s→数字7-10s；四门禁；事实逐句标源；先选科学外壳（排名/数字对比/What-if/争议裁决）并在脚本声明，封面大字问句与站队结尾写进脚本（2026-12-23 用户定，TK调研：holaahuman双人排名165K/crampfire警告特写260K，纯悖论需排名/提问外壳）；`alien_check.py --nova` PASS（含封面/站队机检）。
3. **声音/白模**：Aria+189Hz 干声先行，逐句语速实测；逐秒分镜（前10s逐秒）。
4. **首帧**：先4后2；三卡拼装提示词；逐张量身高1.10-1.14、查脸/服装/性别；用户确认。
5. **视频**：逐段生成（钩子/缩放/收尾优先真生成，微观可静帧推镜试点须用户定）；逐段抽中帧比首帧+量身高+量F0，超差只重抽该段≤1次自动。
6. **组装**：字幕模板（英34/中42、中文16字断行、标题前3.5s、无AILabel）；收藏表半透明；BGM 按上表；抽帧查溢出/黑块/水印。
7. **发布**：防重复查 project.json；勾平台AI声明；删文案文件名尾；上传版≤14MB；封面选双人帧叠黄白大字问句、文案首行同问句、结尾站队提问、发后置顶站队评论；用户确认后发，回报完整URL。
8. **复盘**：24h 播放/评论数/收藏率/完播/关注（带货加点击成交退货）写回 topic-bank 与 project.json；验收线新集24h播放>1,000或评论≥3算钩子成立，连续3集<300改封面/首句不改角色。

## 状态机

每集目录放 `project.json`（模板 templates/project.json）。状态只能顺序推进：
`topic→script→voice→firstframe→video→assembly→publish→review→done`，任一步可→`blocked`（写 blocked_reason），blocked 只能回原步。生成/发布前先查状态防重复；每步完成写 evidence（文件路径/量测值/校验输出），无 evidence 不许推进。校验：`python3 scripts/gate_check.py <project.json>`。

## 提示词拼装

禁止手写整段提示词。`python3 scripts/prompt_assemble.py --scene ... --action ... --scale Macro --dialogue ...` 脚本注入角色卡/身高锚/声音锚/风格前缀/禁项，Agent 只填变量，一次只变一个变量。拼装器拒绝男性/男声/Dacey/烧录标注/黑块等违禁变量。

## 成本纪律

视频段是稀缺资源（周约24-30段估算）：首帧先行挡返工；低清试错；失败只重跑失败段；静帧推镜/收藏表停留替代非关键真生成（试点须用户定）；生成前报段数估算。

## 失败模式

见 references/failure-modes.md，逐条拦截。QC 记录逐项打勾，禁止「零漂移」笼统带过。
