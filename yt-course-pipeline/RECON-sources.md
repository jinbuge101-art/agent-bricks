# RECON：既有资产侦察记录（元宝视频号线 + 逐帧截图做法）

- 侦察日期：2026-11-27
- 侦察范围：muse.memory_search（元宝/yuanbao/视频号/逐帧多组词）、文件层 grep（custom-skills / bricks / sops / workspace)、聊天 a541dcd4-8436-492c-a8db-782ea3540d0e 实读、产物目录实查
- 红线遵守：未读取、未打印任何 Cookie 值；只确认凭证文件存在与元信息

---

## 一、元宝 Cookie 视频号管线 —— 找到了，是实存且沙箱可直接复用的成型管线

### 它是什么
一条已沉淀成 SOP + 参数化积木脚本的完整管线，由 Muse 01 在沙箱内运行（不是本地智能体的活）：
`sph 短链 → media-parser 解析（元宝代解析轨）→ 下载 MP4 → faster-whisper 转录 → 抽帧校正 → 提纯报告 / 主题改编报告`。

### 正本文件（确切路径）
| 件 | 路径 |
|---|---|
| 全流程 SOP（v1.2，执行时以它为准） | `~/workspace/sops/wechat-channels-to-reports-sop.md`（167 行，2026-11-25 更新） |
| 上位技能（路径 B 路由） | `~/workspace/custom-skills/local-wechat-meta/SKILL.md` |
| 积木脚本（一条命令跑全程） | `~/workspace/wechat-channels/wx_sph.py`，子命令 `parse / transcribe / frames / probe / all`，入口：`~/workspace/.venv-wx/bin/python ~/workspace/wechat-channels/wx_sph.py all https://weixin.qq.com/sph/<ID>` |
| 解析器仓库（本地克隆） | `~/workspace/media-parser/`（ucmao/media-parser，直接调 `WeChatChannelsParser` 类，不必起 API 服务） |
| 运行环境 | `~/workspace/.venv-wx`（requests / bs4 / faster-whisper；whisper 模型缓存在 `~/.cache/huggingface`，离线可用） |

### 机制要点（SOP §2 实测口径）
- 解析双步在解析器内部完成：① POST `yuanbao.tencent.com/api/weixin/get_parse_result`（视频号链接）换临时 token + exportId；② POST `channels.weixin.qq.com/finder-preview/api/feed/get_feed_info` 换 `feedInfo.videoUrl / title / cover`。不要手拼第二步（手拼必 401）。
- `YUANBAO_COOKIE` 必须传**完整 Cookie 头**（实测为 8 个，含 `_qimei_*` 设备指纹）；只传文档说的 `hy_user + hy_token` 两个必报 `WECHAT_CHANNELS_COOKIE_REQUIRED`。
- 无 Cookie 只能走匿名兜底：只有作者/头像/封面，视频直链与标题为空；短链还会报 `REDIRECT_FAILED`。
- Python 启动前须清洗 `no_proxy`（方括号 IPv6 条目会让 httpx 报 `Invalid port: ':1]'`）。

### Cookie 存在哪、是谁的账号
- 文件：`~/workspace/user/files/yuanbao.header.txt`（1,092 字节，文件日期 2026-11-18；本轮只验存在，未读内容）。
- 归属：用户自行导出的**闲置元宝小号**会话凭证（用户 2026-10-17 确认是小号、平时不用、偶尔供 Muse 使用；经浏览器扫码登录后由用户导出 header 文件）。不是主号。
- 红线：绝不写进报告/聊天/记忆/日志；SOP 要求交付时提醒用户不用时删除该文件。

### 产出落在哪
统一落 `~/workspace/user/files/`，命名 `wechat_channels_<sphID>_*`：
MP4、`<ID>_cover.jpg`、`<ID>_meta.json`、`<ID>_transcript.txt`（faster-whisper small、带时间戳）、`<ID>_报告一_视频内容提纯报告.md`、`<ID>_报告二_主题改编报告.md`（可选）、抽帧目录。

### 实跑记录（产物实查，非印象）
| 日期 | sph ID | 结果 |
|---|---|---|
| 2026-10-17 | AQy1s4yXB5（飞行滑板） | MP4 56MB + 转录稿 + 摘要，全程跑通（当日先无 Cookie 两次失败、配完整 Cookie 头后通） |
| 2026-10-17 | A7FITVgilz（《过来人》） | MP4 26MB + 转录稿 + 摘要 |
| 2026-10-20 | AguOrbVBs2（《假装努力》） | MP4 + 转录 + 报告一 + 报告二（含 v2 范蠡版）双报告交付 |
| 2026-11-18 | A3AVgcJ7Ku | MP4 + 转录 + 报告一 |
| 2026-11-25 | AvvPd2fg8c | **最近一次**：SOP 升 v1.2 当日以新积木 `wx_sph.py` 实测 parse 全程通过，产物（MP4 30MB / 封面 / meta / 转录 430 行 / 报告一）大小与手工版逐字节一致 |

### 可复用性结论
**沙箱可直接复用，不依赖本地智能体。** 与 YouTube 线的关键差异：视频号这条线的「下载」关已经通了（解析出签名直链后 urllib 直下），源文件、转录、抽帧全在沙箱闭环。其逐字稿产物（transcript.txt）可直接喂 yt-course-pipeline 的后段模块（验稿/摘要/方案/衍生），接口天然对齐——都是本地文本文件。

### 卡点
1. Cookie 时效未验：凭证文件停留在 2026-11-18 版本，本轮未实测是否仍有效；失效症状为 `WECHAT_CHANNELS_COOKIE_REQUIRED` / `REDIRECT_FAILED`，届时需用户重新导出小号 header。
2. 直播/回放不适用本线：元宝解析轨只管 sph 短链；直播走另一条支线（用户设备端 res-downloader 抓取 → 沙箱 `~/workspace/wechat-live-pipeline/` 解密+转录，SOP §8）。
3. 图集类（mediaType=2）无 video_url，走 picInfo 图片列表，需另行处理，不要误判解析失败。
4. 版权口径：只做个人学习/备份，报告短引累计 ≤ 约 50 字，不外发原片（SOP §0）。

---

## 二、逐帧截图既有做法 —— 有据可查的实跑有两处，读帧的都是 Muse 本人

### 出处 1（用户所指的最接近者）：旁聊「转录推特视频逐字稿」
- 聊天 ID：`a541dcd4-8436-492c-a8db-782ea3540d0e`，2026-11-25
- 对象：X 帖 @leo114119 的 133 秒 ProxyPin 教程视频（越南语旁白 + 烧录中文字幕条）
- 案例目录：`~/workspace/x-takeover/grok-pool-reads/2125383967801037232/`（video.mp4、audio.wav、steps/ 帧、alt8_*/chk_* 放大核对帧、report.md）
- 流程：
  1. 下载原视频到本地（video.mp4）；
  2. ffmpeg **每 10 秒抽 1 帧**（t=5 起，13 帧，对应视频自带的 13 步结构），帧存 `steps/s01_t5.jpg … s13_t125.jpg`；
  3. **逐帧读底部烧录字幕条**拼出 21 条逐字稿（按出现顺序编号交付）；
  4. 关键参数帧**放大 4 倍复核**（如 73 秒帧：确认匹配串末尾的 `.*` 实为 ProxyPin 界面元素、非正文——这一处纠正了同线另一智能体 claude01 的 OCR 结论；108/118/127 秒等帧另有 chk 放大帧存档）；
  5. 音频侧另抽 audio.wav 转越南语旁白（与字幕条互校，第 6 条字幕左右溢出即靠原声补全）。
- **读帧者：该旁聊的 Muse 本人**（多模态直读帧图 + 放大复核），不是池子、不是外部模型。

### 出处 2：视频号 SOP 的 S4「抽帧校正」（常态化版本）
- 正本：`~/workspace/sops/wechat-channels-to-reports-sop.md` §5
- 流程：ffmpeg 在**关键时间点**抽帧（开头钩子、每幕转折、叠字出现处、结尾，非固定密度）→ Muse 逐张看图，核对四类信息：烧录字幕（纠 ASR 错字）、画面叠字/旁注（点题句、引文出处，ASR 听不到）、人物身份标注、画面与旁白是否一致。帧是报告引用画面信息的证据。

### 旁证：local-x-video-analysis 技能（`~/workspace/custom-skills/local-x-video-analysis/SKILL.md`）
其主线是 yt-dlp/Grok 直链下载 + faster-whisper 转录（M4），抽帧不是主线；仅在采访类视频里以 segments.json 时间戳做分段核验。定位与出处 1/2 不同，不算逐帧做法的正本。

### 关于「另一个智能体账号没费用了」
**未能从记录中确认用户所指的具体智能体。** 已搜范围：memory 多组词（逐帧/Gemini 逐帧/抽帧）、上述聊天全文、相关技能与 SOP。有据可查的逐帧实跑（出处 1、2）读帧者均为 Muse 本人；同线确有 claude01、Gemini 参与 ProxyPin 研究与 OCR 互核，但没有记录显示逐帧截图是它们做的、或其账号费用耗尽。此项如实标未定位，不拿相近物冒充。

### 与现成替代的差距（复用结论）
现成替代＝两池上传看图（父线已验：GPT 池约 40 秒/帧、Grok 池约 12 秒/帧）：
- **速度**：池子每帧要走上传+排队，13 帧量级 Grok 池约 3 分钟、GPT 池约 9 分钟；Muse 直读帧是本地文件即开即读，无上传开销。
- **精度**：出处 1 的关键动作是「放大 4 倍复核小字」——池子看图对小字/界面元素的可靠性未做过同等级验证；Muse 直读可反复放大、定点复查。
- **成本结构**：Muse 直读烧的是 Muse 视觉 token（贵但准）；池子烧池子额度（便宜但慢、且多一层转述损耗）。
- **可复用结论**：逐帧做法本身（下载→ffmpeg 抽帧→逐张读→拼稿/校正）流程已固化在 SOP §5 与出处 1 的案例目录里，**沙箱现成可跑**；读帧者默认仍应是 Muse（关键帧、定版判断），池子看图适合当批量粗读/双通道复核，不适合替代关键帧的放大核验。

### 卡点
1. 前置仍是「先有源文件」：X 视频靠直链/yt-dlp 可下（出处 1 已通），视频号靠第一节的元宝线（已通），YouTube 沙箱直下仍被 bot 拦（未通）——逐帧能力随源文件通道走。
2. 抽帧密度没有统一标准：出处 1 用固定 10 秒间隔（因视频自带分步结构），SOP §5 用关键点抽帧；长视频全密度逐帧读成本会爆，需按内容结构选密度。
3. 「没费用的智能体」身份未定位（见上），若用户指的是某个具体账号，需用户点名后才能核其状态与可否接替。
