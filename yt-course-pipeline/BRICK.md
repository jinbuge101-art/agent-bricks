# yt-course-pipeline 积木 v2.1

YouTube 课程处理管线：一集课从链接到资产的全流程——取稿、验稿、摘要、
台账、落地方案、衍生产物。执行分工是「池子当耳朵和手、Muse 当脑子」：
重活（读视频、起草）走 Grok/GPT 池子的富裕额度，Muse 只做核验与综合，
token 消耗只有亲自下场干的零头。

2026-11-27 由 Muse 01 从首集实跑（nYZu-VqGOCg）沉淀；v2.0 把落地方案
与衍生产物纳入正式流程，并加「双价值栏」摘要规格。规格正本在本积木，
~/workspace/youtube-courses/PIPELINE.md 为指向本积木的 v2 入口页。
v2.1（2026-11-27）增补「无字幕与视觉素材口径」一节：返帧双池实测
结论 + 无字幕决策树 + 本地 ASR 兜底冒烟数据。

## 全流程

```
链接
 → ① 建档 init        yt_course.py init     meta.json + ledger.md 骨架
 → ② 取稿 fetch       grok-video-read 积木   transcript-raw.md（Grok 池，V4 定版问法）
 → ③ 验稿             Grok 池双问法交叉      VERIFY.md（差异与瑕疵如实记，不悄悄合并）
 → ④ 摘要             Muse/池子基于验稿     digest.md（含双价值栏）→ digest.html 呈现
 → ⑤ 台账             每步回填 ledger.md     全库 INDEX.md 汇总
 → ⑥ 落地方案（按需）  双咨询：Grok+GPT 同题   plan-grok/gpt → plan-final.md（+HTML）
 → ⑦ 衍生产物（按需）  见 DERIVATIVES.md 菜单  公众号文/X帖/小红书/直播脚本/承接物料/SOP/问答卡
```

状态随时可查：`python3 yt_course.py status <视频ID>`。

## 每步的执行者与工具

| 步 | 执行者 | 工具/入口 | 产出 |
|---|---|---|---|
| 建档 | 任一智能体 | 本积木 yt_course.py init | meta.json、ledger.md 骨架 |
| 取稿 | Grok 池 | bricks/grok-video-read/grok_video_read.py --mode transcript（或 yt_course.py fetch 代调） | transcript-raw.md |
| 验稿 | Grok 池（换问法换号） | grok_pool_ask.py（V1 拆解版问法复取头/中/尾交叉）；能直抓字幕轨时加第三方对照 | VERIFY.md |
| 摘要 | Muse（或池子起草+Muse 核） | 基于验过的稿，手写或池子辅助 | digest.md / digest.html |
| 落地方案 | Grok 池 + GPT 池 + Muse | grok_pool_ask.py --session yt-<ID>；gpt_pool.py chat --session yt-plan-<ID>；喂摘要文字不喂视频 | plan-grok.md、plan-gpt.md、plan-final.md/.html |
| 衍生产物 | 按 DERIVATIVES.md 分工 | 模板在 templates/ | 见菜单各条 |
| 续聊追问 | Grok 池 | grok_pool_ask.py ask --session yt-<ID> | 会话历史文件（本地） |

池子入口（不许改其现有行为，只许调用）：
- Grok 池：~/workspace/x-takeover/grok_pool_ask.py（ask/quota/sessions；每问 1 条 fast）
- GPT 池：~/workspace/gpt-pool-sandbox/gpt_pool.py（chat/quota/sessions）
- 取稿：~/workspace/bricks/grok-video-read/grok_video_read.py（问法定版与核验纪律以其 BRICK.md 为准）

## 核验纪律（硬规矩，全部来自实测教训）

1. **验稿双问法**：取稿后必须换问法（V1）、换账号复取代表性段落交叉对读；
   字幕轨能直抓时再加第三方对照。差异、截断、未核实项全记 VERIFY.md，
   不许悄悄合并成一份「干净」稿。
2. **方案双咨询**：落地方案必须两个池子同题各出一版再综合；单边独有的
   数字、天数、承诺一律降级「待核实」。分歧逐项裁决并写明理由。
3. **数字不许编**：稿里没有的价格、时长、转化率、周期天数，一律标
   「待核实/未取到」，不许用口头声称或常识填充（样例：视频时长 Grok
   口头称约 7 分钟，无独立证据，台账记 null）。
4. **阴性结论双通道**：「读不到/没有字幕/已删除」类结论，先换问法或
   换通道复核一轮再采信（依据 AGENTS.md 既定规矩与 grok-video-read 的
   历史教训：单通道阴性误报过两次）。
5. **衍生铁律**：凡引用课中数字，必须标注「原作者个案」，不许写成
   承诺或我们的成绩（详见 DERIVATIVES.md）。

## 无字幕与视觉素材口径（2026-11-27 实测增补）

### 返帧：池子给不了真帧（双池实测）

- **Grok 池**（样本 nYZu-VqGOCg，会话 yt-nYZu-VqGOCg）：明确要求返还
  第 30 秒的真实帧图片，它明确拒绝——帧文件/链接给不了，连指定时刻
  的帧描述与时间戳定位也不给，自称上限是标题/频道/时长等元信息。
- **GPT 池**（同题，会话 yt-article-nYZu-VqGOCg）：同样明确拒绝经
  URL 返真帧，并主动声明不会拿生成图冒充；它声称「上传视频文件后
  可提取实际帧」——**此说法未验**（本轮没真上传文件测），只记为
  待验声明，不许当能力引用。
- 三档分开记：内容级描述（靠字幕轨，非帧级）／时间戳定位／返真帧。
  就返帧这件事，池子三档皆未达，最高只到元信息档。问池子要「截图」
  时，最多让它描述内容，不许指望它交图。
- **红线**：池子有生图能力，换个问法可能直接「画」一张像帧的图。
  凡池子回传的所谓帧图，默认按 AI 生成图怀疑；真帧只认本地抽帧产物。
- **真帧的正确获取方式**：源文件到手后本地 ffmpeg 抽帧
  （ffmpeg -ss <秒> -i <文件> -frames:v 1 out.png）。**已知限制**：
  沙箱直下 YouTube 曾被 bot 拦（yt-dlp 实测被拦），源文件获取通道
  未验通；拿不到源文件时帧这条路就是断的，不许用生成图补位。

### 无字幕决策树

1. **先试 Grok 直读**（现行取稿路）：X 平台视频曾实测在无字幕轨时
   给出歌词逐字稿（疑走音频理解路径），说明「无字幕 ≠ 读不了」；
   但 YouTube 无字幕场景**未验**，且该路本身是概率事件。无字幕时
   验稿自动升一级：双问法之外，关键句必须再找第二通道（烧录字幕
   抽帧、简介、评论区）对上一处；对不上，整稿标「未核实」。
2. **直读不成或不可信 → 本地 ASR 兜底**（faster-whisper）：执行者
   是后台进程——不是 Muse 本人（亲自转等于烧自己的时间与 token），
   也不是池子（池子没有转写通道）。ASR 在后台跑完再收稿；ASR 稿
   与池子稿同等对待，抽查后才进摘要。
3. **ASR 的前置卡点**：先有源文件才有 ASR。沙箱下载 YouTube 被
   bot 拦是已知限制，源文件来源（用户提供/其他通道）目前未验通；
   没有源文件就先解决取源，不要在转写环节空转。

### ASR 冒烟实测（2026-11-27，链路已通）

- 环境：venv 在 ~/agent-tools/asr-venv（faster-whisper 1.2.1；
  **av 必须钉 13.1.0**——新版 av 19 与 1.2.1 的 decode_audio 不
  兼容，实测报错后降版解决）；模型用本地缓存 Systran
  faster-whisper-small（base 亦有缓存，全程 HF_HUB_OFFLINE=1）；
  工具脚本 ~/agent-tools/asr/transcribe.py（内置 no_proxy 方括号
  IPv6 清洗，见 TOOLS.md 历史坑）。
- 耗时：素材为中文 TTS 旁白 20.9 秒（guolaieren_sample/
  narration.mp3）。模型加载 4.3 秒 + 转写 11.2 秒，全程约 15.5 秒；
  转写本体约 0.54×音频时长（本机共享 1.5 核、int8）。推算口径
  （**推算、非实测**）：10 分钟音频约 6 分钟、1 小时约 35 分钟，
  后台跑可接受，不占交互与 Muse token。
- 质量：转写与原视频烧录字幕抽查 2 处（5 秒、16 秒帧）逐字一致
  （仅标点差异）。注意这只是清晰 TTS 的容易档；真人授课的口音、
  噪声、语速影响**未验**，ASR 稿一律抽查后再用。

## 摘要规格（digest.md 固定栏目）

讲什么（一句话）/ 分段要点 / 关键概念 / 可执行事项 /
**双价值栏（v2 新增，两段缺一不可）**：
- 「对我有什么用」：这节课的方法、数据、打法能怎么落到我们自己的
  业务与正在做的事上，具体到动作，不写空话。
- 「对别人有什么用」：这节课的内容能加工成什么给他人价值的产物
  （文章、选题、物料、服务），指向 DERIVATIVES.md 的具体条目。

## 目录规范

课程库根：~/workspace/youtube-courses/，每集一目录 <视频ID>/，全库
INDEX.md 汇总。单集文件清单：

| 文件 | 必备 | 说明 |
|---|---|---|
| meta.json | ✅ | 标题/频道/链接/时长（取不到记 null 并注明原因）/处理时间 |
| transcript-raw.md | ✅ | 逐字稿原稿（含取稿头注：问法、账号、时间） |
| VERIFY.md | ✅ | 验稿方法、抽查结果、差异与瑕疵 |
| digest.md | ✅ | 摘要正本（含双价值栏） |
| digest.html | ✅ | 呈现版（HTML 为当前版，页脚注明；MD 为存档正本） |
| ledger.md | ✅ | 台账：信息/来源/处理/验稿/方案/衍生/上下文/文件位置/状态 |
| plan-grok.md / plan-gpt.md / plan-final.md / plan-final.html | 按需 | 触发落地方案时必备齐四件 |
| article-wechat.md / post-x.md / note-xiaohongshu.md / live-script.md / asset-<关键词>.md / sop-<方法名>.md / cards.md | 按需 | 衍生产物，文件名固定，逐项登记台账 |

## 续聊模型（上下文在哪）

- 池子号本身不记事（临时模式、服务器端不落库）；上下文在我们手里：
  逐字稿 + 会话历史文件 + 台账。
- 继续聊某集课 = 用会话名 yt-<视频ID> 把历史回放给池子（可换号不断线）；
  或直接查库文件由 Muse 答。每集会话名记入台账，首次追问时创建。
- GPT 侧方案会话名：yt-plan-<视频ID>；衍生会话命名见 DERIVATIVES.md 各条。

## 成本口径（经验值，以台账实记为准）

- 基础五步：约 3 条 fast（取稿 1 + 验稿 2），GPT 侧 0；Muse 只读
  摘要与抽查片段，token 量级为「摘要长度」而非「视频长度」。
- 落地方案：约 3–4 问（Grok 主问+至多 1 追问，GPT 1 轮）。
- 衍生产物：单件约 1–3 问，见 DERIVATIVES.md 各条。
- 池子额度背景：Grok 池 100 号 × 30 条/24h、GPT 池 146 号——批量跑课
  时仍要在台账记总量，注意与读帖等其他用途的额度挤占。

## 呈现口径

- 给用户看的长文（摘要、落地方案、公众号文定稿）：**HTML 呈现 + MD
  存档**（用户 2026-11-27 拍板）；HTML 沿用既定报告模板风格（单文件、
  浅/深色自适应），与 MD 同目录，页脚注明 HTML 为当前版、MD 为存档正本。
- 台账、验稿、卡片、物料：MD 即可。

## 验收（2026-11-27，如实记录）

- 标准样例：nYZu-VqGOCg 全套档案 10/10 文件齐（见 status 输出），
  含双咨询落地方案与两个 HTML，是本积木的参照实现。
- 编排脚本冒烟（本轮真跑）：
  - `python3 yt_course.py status nYZu-VqGOCg` 输出（节录）：

    ```
    == nYZu-VqGOCg ==
    标题：AI 影片幫我賺了 75 萬：3 種最賺錢的格式，現場做給你看
    频道：ai網紅研究室
    步骤状态（按文件存在性判定，质量以台账为准）：
      [x] 建档 meta                      meta.json
      [x] 取稿 transcript-raw            transcript-raw.md
      [x] 验稿 VERIFY                    VERIFY.md
      [x] 摘要 digest.md                 digest.md
      [x] 呈现 digest.html               digest.html
      [x] 落地方案·Grok 原稿                 plan-grok.md
      [x] 落地方案·GPT 原稿                  plan-gpt.md
      [x] 落地方案·定版                      plan-final.md
      [x] 落地方案·HTML                    plan-final.html
      [x] 台账 ledger                    ledger.md
    进度：10/10 步有产出文件
    ```

  - `init` 冒烟：在 /tmp/yt-smoke 以假 ID TESTID12345 建档成功
    （meta.json + ledger.md 骨架生成、status 显示 2/10），验后已删。
  - `fetch` 子命令本轮未真跑（红线：本任务不实际调用池子）；其逻辑为
    subprocess 直调 grok_video_read.py 并落盘，与取稿积木自测路径一致，
    首次真实使用时按取稿积木纪律验稿即可。
- 衍生产物菜单中仅「落地方案」已端到端验通；其余各条为已定版规格、
  待首跑验证，首跑结果应回填本节。
- 2026-11-27 增补验证（细节见「无字幕与视觉素材口径」节）：返帧
  双池实测均明确拒绝真帧（Grok 只到元信息档；GPT 声称上传文件后
  可提帧，未验）；本地 ASR 冒烟跑通（faster-whisper small，
  20.9 秒中文旁白全程约 15.5 秒，与烧录字幕抽查 2 处逐字一致）。
