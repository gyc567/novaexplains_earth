# 角色卡（写死）

- Nova：成年女性外星人，银灰制服，原创灰蓝外星人；三视图 `assets/characters/alien-three-view.webp`。逐字特征句：`Nova, an adult female alien science officer in a silver-grey uniform, original grey-blue alien design, same face and outfit in every shot.`
- 地球人：成年亚洲女性，米色家居服；三视图 `assets/characters/heroine-v4-three-view.webp`。逐字：`The Earth woman, an adult Asian woman in beige homewear, same face, hairstyle, age and outfit in every shot.`
- 禁止：男性角色、男声、换脸、变老、换装（脚本阶段声明的场景装除外）、照搬他人IP。
- 身高：Nova=女主×1.12（1.10–1.14），标尺图参考顺序①②③④见 RUNBOOK。锚句由拼装器注入，禁止删改。
- 声音：见 voice-card.md（Aria + 189Hz）。

## 女主版本

上面的米色家居服是 v4 默认卡。project.json 的 heroine_profile 为 next 时，用 characters/heroine-next-topic-three-view.png 的成年女性形象，棕色马尾、黄色蝴蝶结、刘海、白色罗纹背心配红色肩带、藏青色百褶短裙带小徽章。仅替换女主图与服装，保留 Aria、身高、参考顺序和同集一致性。使用 --project 加载，勿在场景字段追加冲突描述。
