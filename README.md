# Nova Explains Earth — 外星人科普全资产

**Nova v4**　[制作规则](RULES.md) · [操作手册](skill/alien-commerce/RUNBOOK.md) · [各阶段价值评审](skill/alien-commerce/references/editorial-review.md) · [鹅集试行稿](nova-tiktok/ep-goose-cancer/script-v4.md) · [升级依据](reports/nova-workflow-review-2026-12-29.md)

> **规则唯一入口：先读根目录 `RULES.md`（v4，2026-12-29），再读 `skill/alien-commerce/RUNBOOK.md` 与四卡（角色/场景/动作/声音）。** 双人均为女性禁男声；身高 Nova=女主×1.12（1.10–1.14）；地球人 edge-tts en-US-AriaNeural 原声（2026-12-24 起）、Nova 原女声 189Hz（180–198）；BGM 组装步才加 Mixkit 候选二 0.35/-16 LUFS；禁烧录「AI生成」只勾平台声明；八步门禁+三确认点+project.json 状态机。冲突时 RULES 优先于本 README 旧清单。

同步日期：2026-12-23（规则 P0 同步；资产清单仍为 2026-12-17 基线，黑洞/鹅/声音样本等后续增量见各目录）。来源：Muse VM ~/workspace/alien-commerce + ~/workspace/custom-skills/alien-commerce。

## 目录结构

- `RULES.md` — 项目规则唯一入口（P0 写死，与 skill RUNBOOK 同源）
- `skill/alien-commerce/` — alien-commerce skill 全量 P0 版（RUNBOOK+四卡+状态机+prompt_assemble/gate_check/alien_check 校验器；身高 1.12、双女声 Aria+189Hz、BGM 组装步、禁烧录标注）
- `memory/长期记忆摘录-外星人科普.md` — 长期记忆相关条目原文（收藏价值原则、平台分工、固定模板、项目状态）+ 四集 TikTok 链接
- `prompts/` — 提示词模板（角色卡、首帧计划、段落提示词、49s/2min 脚本、字幕模板；与 skill/templates 相同，单独放一份方便取用）
- `characters/` — 唯一固定模板：Nova 三视图、女主三视图、女主参考照、1.12 双人标尺图（干净版+标注版）。每集生成参考顺序：①标尺图 ②Nova 三视图 ③女主三视图 ④本段首帧
- `nova-tiktok/` — 启动包、头像、封面、工作流反思报告；`ep-whale/ep-dino/ep-gorilla/ep-cow/` 每集含脚本、ff1–ff6 首帧、ff-sheet、收藏物叠加图、字幕 subs.ass、QC 图、成片、上传版、segments/seg1–6 原生对话段（配音在段内）
- `assets/` — 资产库索引、封面、场景首帧、脚本（角色图见 characters/，音频见 audio/）
- `audio/` — BGM 与配音参考：定版免费 BGM bgm-free-mixkit270.mp3、free-library 候选库+授权说明、ref-audio/ref-bgm（版权曲分离伴奏，仅参考禁止商用）、bgm-original-135bpm.wav（合成版，未采用）
- `reports/` — 工作流复盘、大猩猩调研报告
- 旧目录 `assets/pack/`、`videos/`、`scripts/`、`skill/`（根下旧版）为 2026-12-15 快照，保留未删；新版以本 README 结构为准。

## 未同步（去重/中间文件，VM 上仍有）

- media-generation-* 生成副本（与 ff/seg 正本逐字节相同）、.thumbnails、concat 中间片、ff2 黑块被否版、0.90 作废标尺图、alien-assets-pack.zip（旧包，Mac 已有同大小）。

## 文件清单（181 个文件，合计 466.5 MB）

| 路径 | 字节 | SHA256（前16位） |
|---|---:|---|
| assets/ASSET-INDEX.md | 3783 | 67f90799f6ce09f7 |
| assets/covers/cover-a-conflict.jpg | 240364 | 2ed5fca0c6df434a |
| assets/covers/cover-b-micro.jpg | 255835 | 8c805a2eaef3b195 |
| assets/covers/cover-frame.jpg | 53913 | 4f8cd69c0fe7bc62 |
| assets/scenes-firstframes/ff1.webp | 497048 | 868b5f021f024450 |
| assets/scenes-firstframes/ff2.webp | 625256 | f10b7761e233858d |
| assets/scenes-firstframes/ff3.webp | 585056 | d9b5ca15ed53c1cd |
| assets/scenes-firstframes/ff4.webp | 492982 | 73a3b5ddf44d650e |
| assets/scenes-firstframes/ff5.webp | 393940 | f5e12fe033824785 |
| assets/scenes-firstframes/ff6.webp | 580290 | bb1f61d808ca6b52 |
| assets/scripts/plan-v4.md | 3501 | a8fd34c136515d4c |
| assets/scripts/script-jingdian-chuchen.md | 3189 | 2581a8f6cac91f87 |
| assets/scripts/subs-v3.ass | 2120 | bc85df049e929d7f |
| assets/scripts/voiceover-script-v3.md | 3661 | 50daefcd693aafc0 |
| audio/bgm-free-mixkit270.mp3 | 3117138 | 3551e35bc1e8b78d |
| audio/bgm-original-135bpm.wav | 10662444 | 5f3cd8996bf2d146 |
| audio/free-library/LICENSE-NOTE.md | 313 | 8ed10a6685257ad4 |
| audio/free-library/mixkit-2.mp3 | 3664001 | 2f5ed23f2c51b5aa |
| audio/free-library/mixkit-270.mp3 | 3117138 | 3551e35bc1e8b78d |
| audio/free-library/mixkit-508.mp3 | 4393631 | 9459b15ed502a82a |
| audio/free-library/mixkit-536.mp3 | 4393631 | 9459b15ed502a82a |
| audio/free-library/mixkit-595.mp3 | 4898780 | fda04cb4597c1ffd |
| audio/free-library/mixkit-647.mp3 | 4499866 | 814d6b2211952805 |
| audio/free-library/mixkit-673.mp3 | 3821027 | 7a433434231e9dd2 |
| audio/free-library/mixkit-846.mp3 | 4043432 | f808de57c5ac1da5 |
| audio/ref-audio.mp3 | 394969 | 0e67923ccf4a804e |
| audio/ref-bgm.wav | 8699948 | 7ec80682e7dd349e |
| characters/alien-three-view.webp | 165856 | ecd13f24c58a45cc |
| characters/earth-woman-v1-three-view.webp | 224136 | 347bf800e6b70438 |
| characters/heroine-v4-ref.jpg | 195228 | 63803ff5a90ef7ef |
| characters/heroine-v4-three-view.webp | 212358 | 6db48d8736324e1e |
| characters/nova-heroine-height-scale-1.12-annotated.webp | 193370 | af801506cb78478d |
| characters/nova-heroine-height-scale-1.12.webp | 181938 | 413467129be5dd9f |
| memory/长期记忆摘录-外星人科普.md | 7868 | 054e4e52f6df3eb6 |
| nova-tiktok/avatar-a.jpg | 26244 | 418a293cbc0b452b |
| nova-tiktok/avatar-b.jpg | 30090 | 30de1337c230a0af |
| nova-tiktok/avatar-nova.jpg | 22444 | 5f100220a68cac20 |
| nova-tiktok/ep-cow/chart-overlay.png | 67108 | afa050a46ac91be4 |
| nova-tiktok/ep-cow/ff-sheet.jpg | 510889 | 767aaccd195d9769 |
| nova-tiktok/ep-cow/ff1.webp | 745086 | dbf458c7406bc011 |
| nova-tiktok/ep-cow/ff2.webp | 849204 | e7593f54d005c397 |
| nova-tiktok/ep-cow/ff3.webp | 1085976 | ace0f23e40aea8ca |
| nova-tiktok/ep-cow/ff4.webp | 704782 | 30c51adee3d45aaf |
| nova-tiktok/ep-cow/ff5.webp | 1034206 | c842891e912c8afb |
| nova-tiktok/ep-cow/ff6.webp | 822144 | b614db5d33a24b42 |
| nova-tiktok/ep-cow/nova-cow-muscle-upload.mp4 | 11098782 | 30c1d83d7822ac98 |
| nova-tiktok/ep-cow/nova-cow-muscle.mp4 | 38484158 | a49f507ee840444a |
| nova-tiktok/ep-cow/qc/final-13.jpg | 107956 | 25f72319017fe4cc |
| nova-tiktok/ep-cow/qc/final-2.jpg | 108317 | 692759d4c5ab0305 |
| nova-tiktok/ep-cow/qc/final-25.jpg | 85789 | 1669cb9758b108b7 |
| nova-tiktok/ep-cow/qc/final-35.jpg | 80706 | 7d1feaa3a1bbc803 |
| nova-tiktok/ep-cow/qc/final-45.jpg | 85585 | 02518ac411519e97 |
| nova-tiktok/ep-cow/qc/final-55.jpg | 94644 | 1d94426e3921c007 |
| nova-tiktok/ep-cow/qc/final-sheet.jpg | 432689 | 91bce907ca05e274 |
| nova-tiktok/ep-cow/qc/seg1-mid.jpg | 91279 | 9756aca41f52acbf |
| nova-tiktok/ep-cow/qc/seg2-mid.jpg | 85042 | a750fe5957d2ca83 |
| nova-tiktok/ep-cow/qc/seg3-mid.jpg | 80214 | f56fe977f2e5c6b0 |
| nova-tiktok/ep-cow/qc/seg4-mid.jpg | 76780 | 20b74c70459e9962 |
| nova-tiktok/ep-cow/qc/seg5-mid.jpg | 76122 | 7010bc80c3adce89 |
| nova-tiktok/ep-cow/qc/seg6-mid.jpg | 87925 | 8b2b22effd43697e |
| nova-tiktok/ep-cow/script-draft.md | 3651 | bb6748120e711ffc |
| nova-tiktok/ep-cow/segments/seg1.mp4 | 15399824 | dacfda9a836ccb0e |
| nova-tiktok/ep-cow/segments/seg2.mp4 | 18720838 | 63fd29ac539d55fd |
| nova-tiktok/ep-cow/segments/seg3.mp4 | 16257855 | 856aff9c7ac826d5 |
| nova-tiktok/ep-cow/segments/seg4.mp4 | 17193328 | 079c261c00391ca3 |
| nova-tiktok/ep-cow/segments/seg5.mp4 | 17612717 | fa31ffe8765b1cd3 |
| nova-tiktok/ep-cow/segments/seg6.mp4 | 14198877 | 766df3be5f12db60 |
| nova-tiktok/ep-cow/subs.ass | 2814 | 0714bbcd3b182e9b |
| nova-tiktok/ep-dino/ff-sheet.jpg | 400339 | 7aa4f23f717ce0ce |
| nova-tiktok/ep-dino/ff1.webp | 398468 | e9ac1adfa77b2919 |
| nova-tiktok/ep-dino/ff2.webp | 679600 | dda1b4923b79becc |
| nova-tiktok/ep-dino/ff3.webp | 726484 | d9695e82590b1184 |
| nova-tiktok/ep-dino/ff4.webp | 576152 | 59d81b4bf046f609 |
| nova-tiktok/ep-dino/ff5.webp | 495586 | ef8bd363035028f4 |
| nova-tiktok/ep-dino/ff6.webp | 529470 | ccd58ab361e7562f |
| nova-tiktok/ep-dino/nova-dino-cancer-upload.mp4 | 10358040 | 4735289e106413b5 |
| nova-tiktok/ep-dino/nova-dino-cancer.mp4 | 27026194 | 3867fdf3bfa50db7 |
| nova-tiktok/ep-dino/qc/final-sheet.jpg | 106043 | 16f3f488e31acd72 |
| nova-tiktok/ep-dino/qc/final15.jpg | 71476 | 4591be2585c160e9 |
| nova-tiktok/ep-dino/qc/final2.jpg | 81532 | ae68ed070400259d |
| nova-tiktok/ep-dino/qc/final35.jpg | 82874 | f440c0dc13873eda |
| nova-tiktok/ep-dino/qc/final55.jpg | 70812 | fb9c3a71ed15c0cd |
| nova-tiktok/ep-dino/qc/mid-sheet.jpg | 124259 | 328755ea192df192 |
| nova-tiktok/ep-dino/qc/mid1.jpg | 47158 | c944e0f8ff2f0ce8 |
| nova-tiktok/ep-dino/qc/mid2.jpg | 61203 | de03f2437468cdb3 |
| nova-tiktok/ep-dino/qc/mid3.jpg | 68070 | 47c918e34acb6ede |
| nova-tiktok/ep-dino/qc/mid4.jpg | 79224 | 89c52b394cb860ca |
| nova-tiktok/ep-dino/qc/mid5.jpg | 57090 | 524fbc9e23d72295 |
| nova-tiktok/ep-dino/qc/mid6.jpg | 62064 | 2ee4b97d224411ad |
| nova-tiktok/ep-dino/script.md | 3354 | 484788f327bab1c2 |
| nova-tiktok/ep-dino/segments/seg1.mp4 | 3698597 | 0138d777f60a1145 |
| nova-tiktok/ep-dino/segments/seg2.mp4 | 5641215 | fd215e53d8850f9a |
| nova-tiktok/ep-dino/segments/seg3.mp4 | 7581207 | ff55021a5dcb2f94 |
| nova-tiktok/ep-dino/segments/seg4.mp4 | 6397343 | e743cf7066a4f77b |
| nova-tiktok/ep-dino/segments/seg5.mp4 | 4607387 | 28c16598bf183f06 |
| nova-tiktok/ep-dino/segments/seg6.mp4 | 3558049 | 92b250cba8bfa49d |
| nova-tiktok/ep-dino/subs.ass | 3220 | 4354d97150c6e56a |
| nova-tiktok/ep-gorilla/ff-sheet.jpg | 428570 | beea1cc4753fab20 |
| nova-tiktok/ep-gorilla/ff1.webp | 833948 | cac8d4d33393f7b2 |
| nova-tiktok/ep-gorilla/ff2.webp | 329468 | 800a6f8000afeca8 |
| nova-tiktok/ep-gorilla/ff3.webp | 623564 | 48041fd2240196f7 |
| nova-tiktok/ep-gorilla/ff4.webp | 520890 | 6f5543bf8a81486c |
| nova-tiktok/ep-gorilla/ff5.webp | 599558 | af07c6939518bb0a |
| nova-tiktok/ep-gorilla/ff6.webp | 701864 | b9dafa45c15d2f53 |
| nova-tiktok/ep-gorilla/myth-overlay.png | 37511 | b3b309430da4db7a |
| nova-tiktok/ep-gorilla/nova-gorilla-fat-upload.mp4 | 8176437 | 655c71107cebbd96 |
| nova-tiktok/ep-gorilla/nova-gorilla-fat.mp4 | 19645325 | 23d5ed0325b27ffc |
| nova-tiktok/ep-gorilla/qc/final-13.jpg | 90131 | f61a983c4da234af |
| nova-tiktok/ep-gorilla/qc/final-2.jpg | 110408 | 596da82a5454b56a |
| nova-tiktok/ep-gorilla/qc/final-25.jpg | 77321 | bf593f8152adc640 |
| nova-tiktok/ep-gorilla/qc/final-35.jpg | 91627 | 9c297eaff6ee6ac7 |
| nova-tiktok/ep-gorilla/qc/final-45.jpg | 85993 | 2a468256645a3708 |
| nova-tiktok/ep-gorilla/qc/final-55.jpg | 91922 | 48a1e8707c1a9a8a |
| nova-tiktok/ep-gorilla/qc/final-sheet.jpg | 307605 | 70e07efaa030c221 |
| nova-tiktok/ep-gorilla/qc/final-sheet2.jpg | 166890 | 8eb1d5c983ca9216 |
| nova-tiktok/ep-gorilla/qc/seg1-mid.jpg | 93743 | 8cdf3e98714890ed |
| nova-tiktok/ep-gorilla/qc/seg2-mid.jpg | 51191 | 60f41236a880f19c |
| nova-tiktok/ep-gorilla/qc/seg3-mid.jpg | 64606 | 75138de669e26f67 |
| nova-tiktok/ep-gorilla/qc/seg4-mid.jpg | 74475 | e07e313c07cb89b4 |
| nova-tiktok/ep-gorilla/qc/seg5-mid.jpg | 78176 | d00ec64be7fededd |
| nova-tiktok/ep-gorilla/qc/seg6-mid.jpg | 79588 | 07691539dad51b1e |
| nova-tiktok/ep-gorilla/script.md | 9160 | 161d9397cea23190 |
| nova-tiktok/ep-gorilla/segments/seg1.mp4 | 16250104 | 46e707c7f8be63a4 |
| nova-tiktok/ep-gorilla/segments/seg2.mp4 | 9013472 | 80a43b2f378804f9 |
| nova-tiktok/ep-gorilla/segments/seg3.mp4 | 15772217 | 3b4df1401b47df37 |
| nova-tiktok/ep-gorilla/segments/seg4.mp4 | 11007776 | 7e335a99ebfa4b2f |
| nova-tiktok/ep-gorilla/segments/seg5.mp4 | 11453034 | 212750ae693b0c4b |
| nova-tiktok/ep-gorilla/segments/seg6.mp4 | 13336489 | ef212eaa7833db5d |
| nova-tiktok/ep-gorilla/subs.ass | 3259 | 43cb94cbc1741526 |
| nova-tiktok/ep-gorilla/table-overlay.png | 70719 | 3f930eae2106845f |
| nova-tiktok/ep-whale/ff1.webp | 501000 | 387afcc9fa996d8d |
| nova-tiktok/ep-whale/ff2.webp | 799650 | 261283140afab3e1 |
| nova-tiktok/ep-whale/ff3.webp | 510612 | bf21e56e69454b4f |
| nova-tiktok/ep-whale/ff4.webp | 714788 | d98e9b5c3e6efa6d |
| nova-tiktok/ep-whale/ff5.webp | 406538 | 7b6a9b7ea4174894 |
| nova-tiktok/ep-whale/ff6.webp | 504362 | b184d96e7640c2d4 |
| nova-tiktok/ep-whale/nova-whale-cancer.mp4 | 26881456 | 396548f9f5b34a31 |
| nova-tiktok/ep-whale/qc-15.jpg | 74712 | 65226b7c08ad2826 |
| nova-tiktok/ep-whale/qc-25.jpg | 54106 | 77cfd90e0e5d23b9 |
| nova-tiktok/ep-whale/qc-35.jpg | 90417 | 49eb7378a7350d66 |
| nova-tiktok/ep-whale/qc-45.jpg | 70554 | 2e240377516bb26c |
| nova-tiktok/ep-whale/qc-5.jpg | 68102 | e55e403da838dc85 |
| nova-tiktok/ep-whale/qc-55.jpg | 72296 | f078251181e1bffe |
| nova-tiktok/ep-whale/qc-check.jpg | 93182 | 1b021811120e170b |
| nova-tiktok/ep-whale/qc-sheet.jpg | 166168 | 498eb7ee52b39313 |
| nova-tiktok/ep-whale/script-v2-factchecked.md | 5073 | 153ae4bb453586d4 |
| nova-tiktok/ep-whale/script.md | 3169 | df801619863668f0 |
| nova-tiktok/ep-whale/segments/seg1.mp4 | 6529140 | 5fea5598f501c86f |
| nova-tiktok/ep-whale/segments/seg2.mp4 | 4310387 | 8b07d5d1c0cae614 |
| nova-tiktok/ep-whale/segments/seg3.mp4 | 4565431 | 1dd99b33a0fc82c4 |
| nova-tiktok/ep-whale/segments/seg4.mp4 | 9599166 | a8477e8ff4ac367e |
| nova-tiktok/ep-whale/segments/seg5.mp4 | 3601421 | 72e255fc31b8c988 |
| nova-tiktok/ep-whale/segments/seg6.mp4 | 4849408 | 1db6044a7ce325a2 |
| nova-tiktok/ep-whale/subs.ass | 3490 | af3a8ef37ce101fe |
| nova-tiktok/launch-pack.md | 999 | 5e5730aa7174a38c |
| nova-tiktok/nova-cover.jpg | 595800 | c607b2441a75515f |
| nova-tiktok/nova-cover.webp | 427760 | 2c357de1b90e3890 |
| nova-tiktok/workflow-review-2026-12-17.html | 10695 | dbbdcecb77108bc9 |
| prompts/character-sheet.md | 2636 | c348a28197d71729 |
| prompts/firstframe-plan.md | 1369 | 9c4bcced2c92232b |
| prompts/script-2min.md | 1530 | 12effa633c07b47b |
| prompts/script-49s.md | 2807 | b36ff018d00d760d |
| prompts/segment-prompt.md | 3311 | 9daa70c3a23532da |
| prompts/subtitle-template.ass | 2290 | 2ecb7d1fc6bcc3e1 |
| reports/gorilla-research-report.html | 13376 | 320d32f35793678b |
| reports/workflow-review-alien-commerce.html | 6520 | 73dd95334dfafc59 |
| skill/alien-commerce/SKILL.md | 23097 | bb8e49b1c600d775 |
| skill/alien-commerce/examples/sample-jingdian-chuchen.md | 3189 | 2581a8f6cac91f87 |
| skill/alien-commerce/references/compliance-qc.md | 3367 | 553e0651804bfeb8 |
| skill/alien-commerce/references/product-angles.md | 3358 | eba65101d10d3112 |
| skill/alien-commerce/references/production-playbook.md | 2883 | 2540c59a37c2689d |
| skill/alien-commerce/references/source-case.md | 3941 | 385db35703f6bf05 |
| skill/alien-commerce/references/topic-bank.md | 2393 | f5f370518cc37150 |
| skill/alien-commerce/scripts/alien_check.py | 6387 | 868188d610ff34cb |
| skill/alien-commerce/templates/character-sheet.md | 2636 | c348a28197d71729 |
| skill/alien-commerce/templates/firstframe-plan.md | 1369 | 9c4bcced2c92232b |
| skill/alien-commerce/templates/script-2min.md | 1530 | 12effa633c07b47b |
| skill/alien-commerce/templates/script-49s.md | 2807 | b36ff018d00d760d |
| skill/alien-commerce/templates/segment-prompt.md | 3311 | 9daa70c3a23532da |
| skill/alien-commerce/templates/subtitle-template.ass | 2290 | 2ecb7d1fc6bcc3e1 |
| skill/alien-commerce/tests/test_alien_check.py | 1893 | f3fd05a75a1caeac |
