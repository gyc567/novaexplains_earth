# Nova 反抽卡与图频强对齐作战手册（Anti-Gacha Playbook）

> 目标：**把单集生图抽卡压到每段 ≤ 2 次、生视频压到每段 ≤ 1 次**，并让每一帧画面、道具、站位、动作节拍与配音文案 100% 咬合。

---

## 一、历史真实踩坑复盘（零编造）

| 痛点类型 | 真实案例 | 根因 | 对应根治机制 |
|---|---|---|---|
| **三视图遮挡/贴边导致连锁重画** | 铸铁锅集 `heroine-western-mature-three-view.jpg` (v1) 贴边遮挡，被迫重做 v2 并补白边 | 脏参考图直接喂给首帧模型，引发切头、四肢错位、人物漂移 | `image_qc.py check --mode turnaround` + `pad-turnaround` 硬拦 |
| **高失败物理动作硬让视频模型演** | 铸铁锅集 Seg1「铁锅从天而降砸草地＋扬尘＋单手接锅不碰人」 | 10 秒视频模型处理复杂坠落碰撞易穿模、道具瞬移、人脸变形 | `shot_plan.py` 自动识别高失败物理词并强制写入 `safe_choreography_notes`（首帧直接锚定落地状态） |
| **文案与画面脱节/空泛挥手** | 之前 `prompt_assemble.py` 仅拼 5 段自由文本，未绑定 `manifest.json` 逐句秒数与道具清单 | 生视频不知道哪一秒谁在说话、文案提到的具体道具（洗洁精/海绵/擦干/薄涂油）容易漏掉 | `shot_plan.py` 生成 `shot-spec.json`，锁死 `must_show` + `beat_timeline`（每 10 秒 2–3 拍对齐秒数） |
| **让 AI 画文字/卡片导致乱码与黑块** | 早期集封面与信息卡出现 `大黑块`、英文封面混入中文系列行 `—冷知识科普—` | 生图/生视频模型渲染小字和 UI 极不稳定，抽卡浪费严重 | 严格执行 **Text-Free Generation**，`shot_plan.py --validate` 与 `gate_check.py --shot-spec` 拦截任何要求 AI 画字的提示词 |
| **参考图堆太多/站位左右互换** | 跨段切镜时 Nova 与女主左右互换、身高比偏离 1.12x | 喂入 >4 张冲突参考图或未声明 `LEFT/RIGHT` 空间锁定 | `prompt_assemble.py` 强制 **Reference-Image Stacking Protocol**（上限 4 张有序参考图）与 `Nova LEFT / Heroine RIGHT` |
| **80% 合格的图盲目重抽** | 构图人物都对，仅留白不够或单个道具偏差，却推倒重抽 | 盲目重抽丢失已锁定的脸型和站位，抽卡次数指数级膨胀 | 执行 **Edit-in-Place 优先** 与硬预算（首帧 ≤2 次，视频 ≤1 次） |
| **封面顶部留白不足被抖音裁切** | 抖音 3:4 与 4:3 信息流裁切容易压到标题或切头 | Seg1/封面首帧未提前预留顶部安全区 | `shot_plan.py` 强制 `seg1` 满足 `cover_headroom_min_pct >= 22`，配合 `post_production.py covers` 安全框质检 |

---

## 二、6 条反抽卡铁律（6-Point Anti-Gacha Protocol）

### 1. 参考图叠放纪律（Reference-Stack Discipline）
- 每段最多喂 **3–4 张互不冲突的干净参考图**，顺序固定：
  1. `characters/alien-three-view.jpg`（Nova 三视图）
  2. `characters/<heroine-three-view>.jpg`（女主三视图，须通过 `image_qc.py` 留白质检）
  3. `characters/<height-scale-1.12>.jpg`（1.12x 双人身高标尺图）
  4. 同场景下一段时：`continuity/seg(N-1)-last-frame.jpg`；生视频时：`firstframes/ffN.jpg`
- **禁止**把贴边、切头、带杂字或比例错误的图喂进参考栈。

### 2. 纯净无字生成（Text-Free Generation）
- 生图、生视频提示词**严禁要求模型绘制任何可读文字、标题、字幕、速查表、UI 或水印**。
- 100% 的标题、双语/纯英速查表、字幕、封面文字全部由 `post_production.py`（PIL / FFmpeg）在后期精准渲染。

### 3. 先签《镜头对齐契约》，再画第一个像素（Shot-Spec Before Pixels）
- 配音完成产出 `voice/manifest.json` 后，立刻运行：
  ```bash
  python3 scripts/shot_plan.py --script script-draft.md --manifest voice/manifest.json --out shot-spec.json --heroine western-mature
  python3 scripts/gate_check.py --shot-spec shot-spec.json --script script-draft.md
  ```
- 用 `prompt_assemble.py --shot-spec shot-spec.json --mode both` 直接导出 6 段首帧与视频提示词，保证：
  - 每段 `must_show` 覆盖文案核心名词与道具；
  - 每 10 秒视频锁定 **2–3 拍**（`0–3.5s / 3.5–7.0s / 7.0–10.0s`），明确标出**谁在几秒说话**；
  - 镜头运动锁定单一温和动作（固定机位或缓慢推镜）。

### 4. 安全动作编排替代高失败物理（Safe Choreography Over High-Failure Physics）
- 遇到「高空坠落砸地」「空中接物」「360° 急速转身」「多物体飞溅」「手机屏幕小字」等高失败动作：
  - **在首帧直接锚定落地/结果态**（例如铁锅已稳稳落在草地并带一小圈尘土，Nova 弯腰单手提起），而不是赌视频模型能演好半空碰撞；
  - 把大角度转身改成 15°–30° 轻微侧身，把屏幕文字留给后期叠加。

### 5. 原位修图优先于盲目重抽（Edit-in-Place Over Blind Re-Roll）
- 首帧预算 **≤ 2 次**，视频预算 **≤ 1 次**。
- 决策表：
  - **仅留白/切边问题** → 不重抽！直接用 `image_qc.py pad-turnaround` 或纯色补边。
  - **人物/构图 80% 合格，仅单个道具或表情偏差** → 把当前生成图作为主参考图做局部定向编辑（in-place edit），**禁止从零重抽**。
  - **连续 2 次失败** → 立即停止抽卡，记录原因到 `gacha_budget.retry_log`，**简化动作或拆解构图**后再试。

### 6. 质检通过的首帧才准生视频 + 末帧续接（Verified First-Frame + Last-Frame Handoff）
- 未通过 `image_qc.py`（留白、无切头、身高比 1.10–1.14）与 `shot_plan.py --validate` 的首帧，**绝不送进视频模型**。
- 同场景连续段（如厨房 Seg4 → Seg5）优先抽取上一段干净末帧作为下一段首帧参考，彻底消除换景、换光、道具瞬移。
