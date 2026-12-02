# 调研清单：下载 + 转写渠道盘点（RESEARCH-channels）

- 核实日期：2026-11-27（全部条目；价格/额度以当日官方页与 GitHub 仓为准，变动快，使用前复核）
- 背景约束：沙箱出口是机房 IP，YouTube 直下被 bot 拦；本地已装 faster-whisper small（精度一般）；用户本地有多家 API key，后续可能提供
- 沙箱实测规格（2026-11-27 本机读取）：4 vCPU 可见（运行时共享 CPU 约 1.5 核）、内存约 8 GB（当时可用约 3.6 GB）、无 GPU、AMD EPYC
- 标注约定：「未核实」= 没在官方页/GitHub 仓核到，不当事实用；第三方博客数字只作旁证并注明

---

## 一、YouTube 下载绕行

### 1.1 yt-dlp（本体）
- 用途：YouTube 等 1700+ 站点的下载主力，CLI/Python 库
- 现状：仍在高频维护。最新稳定版 2026.10.26（2026-10-26 发布），GitHub 约 209k stars，2026 年已发 12 个稳定版
- 关键变化：自 2025.11.12 起 YouTube 全功能**必须带 JS 运行时**（Deno ≥2.3 默认，或 Node ≥20/22 解 n/sig 挑战），无运行时格式会缺失
- bot 墙现状：机房/云 IP 几乎必撞「Sign in to confirm you're not a bot」；维护者明言机房 IP「易被封，我们帮不了」。两条绕行：
  - **Cookie 方案**：`--cookies-from-browser` 或 Netscape 格式 cookie 文件。Chrome 127+ 应用绑定加密使外部提取失效，**Firefox 是唯一可行的 cookie 来源**；cookie 约两周轮换/过期，且在服务器上用真账号 cookie 有连带封号风险
  - **PO Token 方案**：`bgutil-ytdlp-pot-provider`（yt-dlp 维护者圈作品）无浏览器生成逐视频 PO Token（Token 绑视频 ID、约 6 小时过期）；需 yt-dlp ≥2025.05.22 + Node ≥18，有 Docker 镜像；官方口径：给了 Token 也**不保证**绕过 403
- 要什么 key：无 key；cookie 方案要一个真实登录的 YouTube 账号 cookie
- 沙箱可跑：工具本身可跑（pip + deno/node）；**成败取决于出口 IP + POT/cookie，不是工具问题**。沙箱机房 IP 下属「可试、不保证」，需实测
- 出处：https://pickuma.com/for-dev/yt-dlp-cli-video-downloader-2026/ ；https://pypi.org/project/bgutil-ytdlp-pot-provider/1.2.0/ ；https://github.com/franciscobmacedo/postreef-skills/blob/main/skills/yt-dlp-troubleshooting/SKILL.md

### 1.2 cobalt（imputnet/cobalt）
- 用途：自托管下载 API（JSON 接口 + Web UI），支持 YouTube/TikTok/X 等 20+ 平台
- 现状：约 44.8k stars，版本 11.7（2026-04）；**主仓自 2026-04-06 起无新提交**（第三方目录观察， extractor 类项目停更即风险信号）
- 可用性：官方公共实例 cobalt.tools **对 YouTube 已被封、不可用**；自托管实例绕开的是「公共实例 IP 被封」，若自托管在同样被标记的机房 IP 上，问题依旧
- 要什么 key：无（自托管 Docker，`ghcr.io/imputnet/cobalt:11`）
- 沙箱可跑：可跑（Node/Docker），但对 YouTube 的实际成功率同样卡在出口 IP，**未核实**能在沙箱 IP 下稳定下 YouTube
- 出处：https://github.com/ZhenningLang/GitHub-Michelin/blob/HEAD/categories/media-download/cobalt.md ；https://railway.com/deploy/cobalt-youtube-downloader ；https://www.ithub.directory/media-downloaders/cobalt

### 1.3 pytube / pytubefix
- 用途：Python YouTube 下载库
- 现状：**pytube 本体已停更**（最后发布 15.0.0，2023-05）；维护中的分支是 **pytubefix**（11.2.1，2026-10-16，约 1.7k stars）
- 可用性：本地住宅 IP 可用；部署到云/机房 IP 同样撞 bot 墙或 403，多方实测一致
- 要什么 key：无
- 沙箱可跑：可装可跑，但对沙箱 IP 无额外绕行能力，不优于 yt-dlp
- 出处：https://pickuma.com/for-dev/yt-dlp-cli-video-downloader-2026/ ；https://www.importly.io/blog/youtube-video-download-python

### 1.4 Invidious 公共实例
- 用途：YouTube 第三方前端，可看视频/取字幕/走其 API
- 现状：项目仍维护（最新 v2.20261114.0，2026-11-14），但**官方公共实例清单已缩到 4 个 clearnet 实例**（2026-11-20：inv.nadeko.net、invidious.nerdvpn.de、yt.chocolatemoo53.com、invidious.tiekoetter.com；另有 2026-09 的第三方名单含 invidious.f5.si）；官方明言清单外实例不可信、建议自托管
- 可用性风险：实例被 Google 限流是常态，**字幕经常因限流失败**（官方文档自述）；自托管还需额外部署 invidious-companion
- 要什么 key：无
- 沙箱可跑：调公共实例 API 可跑，但稳定性差，只适合机会性取字幕/元信息，不适合当下载主通道
- 出处：https://raw.githubusercontent.com/iv-org/documentation/master/docs/instances.md ；https://www.ithub.directory/media-players-streaming/invidious ；https://shortlisted.tools/products/invidious

**本块小结**：下载工具都活着，死结是出口 IP。沙箱内零成本可试的顺序：yt-dlp（deno + bgutil POT）→ Invidious 公共实例取字幕；真要稳定下源文件，要么换住宅出口，要么走用户本地网络。

---

## 二、视频号下载（GitHub 开源）

### 2.1 QinGeneral/wx-downloader ★与用户「元宝 Cookie」记忆对得上
- 用途：视频号 sph 分享链接 → MP4 下载，CLI，支持单条/JSON 批量/去重
- 原理：**腾讯元宝完整 Cookie 登录**（浏览器登录时抓 `hy_user`/`hy_token` 等完整 Cookie 存本地，权限 0600），用元宝解析接口换播放地址后直连下载；下载请求本身不带元宝 Cookie。无需微信客户端、无需抓包代理
- 活跃度：93 stars / 7 forks，仓建于 2026-09-19，PyPI v0.1.2 在售，40 项测试；作者实测真实视频下载 8,155,895 字节、ffprobe 验 H.264+AAC、73.45 秒
- 登录摩擦：首次 `wx-downloader login` 需用户在浏览器里**扫码或手机号登录元宝**（Chrome/Playwright Chromium/Edge），凭据过期重登；程序不读日常浏览器配置
- 风险：元宝与视频号接口非稳定公开 API，接口变了就得等更新；用的是用户自己的元宝登录态
- 要什么 key：元宝账号登录（Cookie），无 API key
- 沙箱可跑：CLI 可装（PyPI）；但登录一步是交互式浏览器扫码，沙箱无头环境需另想办法完成首次登录——**更适合在用户本地跑**，或登录凭据在本地生成后带入
- 许可：MIT + Commons Clause
- 出处：https://github.com/QinGeneral/wx-downloader

### 2.2 Bearshineliu/wechat-channels-downloader
- 用途：同上，sph 链接 → 腾讯 CDN 明文 MP4；同时打包成 Agent Skill（SKILL.md）
- 原理：元宝解析接口（**匿名 cookie**，Playwright 借系统 Edge/Chrome 的浏览器上下文）→ 取 `playable_url` 里的 `eid` → 视频号 feed 接口 → `h264VideoInfo.videoUrl` → CDN 直下明文 MP4。免微信扫码、免抓包、免装证书
- 活跃度：**0 stars、7 commits，仓建于 2026-11-04**——非常新，无社区验证
- 已知限制（作者自述）：清晰度由平台定一档（普通账号常见上限 576p/720p）；付费/会员/私密/已删除内容解析不了；播放凭证有效期数天（脚本每次重解析）
- 要什么 key：无（匿名 cookie）
- 沙箱可跑：依赖系统 Chrome/Edge 的 Playwright 上下文，沙箱内需装 Chromium 替代，**未核实**；匿名 cookie 路线长期稳定性**未核实**
- 出处：https://github.com/Bearshineliu/wechat-channels-downloader

### 2.3 xieyangyunpiao/wx_vedio_download（老路线，备查）
- 用途/原理：本地代理抓包（SunnyNet MITM + 装根证书）在微信 PC 端页面注入下载按钮，下载后解密
- 活跃度：更新记录停在 2025-08；作者自荐改用 WechatVideoSniffer2.0 求稳
- 沙箱可跑：否——要管理员权限 + 微信 PC 客户端在跑，纯桌面路线
- 出处：https://github.com/xieyangyunpiao/wx_vedio_download

**本块小结**：视频号下载已被「元宝解析」路线打通，不再需要抓包。主选 wx-downloader（要用户元宝登录一次），免登录的匿名版存在但太新，只能当备选试。

---

## 三、云端转写 API（免费 key / 免费额度）

> 先回答用户的记忆点：「好几家有免费 key 能听中英文转写」——**属实**。真有长期/大额免费口径的是 Groq（每天 8 小时音频）、Gladia（每月 10 小时循环）、Deepgram（一次性 $200≈700+ 小时）、腾讯云（每月 10 小时循环）四家；其余各有试用额度，逐家如下。

### 3.1 Groq（Whisper large-v3 托管）★海外首选
- 免费口径：Free 计划**免绑卡**，whisper-large-v3 与 whisper-large-v3-turbo 同额度：20 请求/分钟、2,000 请求/天、7,200 音频秒/小时、**28,800 音频秒/天 = 每天 8 小时音频**，超限回 429 不扣费
- 付费价（超额后）：large-v3 $0.111/小时、turbo $0.04/小时（Batch 再半价）
- 中文：Whisper 原生 99 语种含中文，质量 = large-v3 本体水平
- 英文：同上，第一梯队
- 限制：免费层单文件上限 25 MB（付费 100 MB），长音频要本地切片；无说话人分离
- 要什么 key：GroqCloud 账号 API key（注册即得）
- 调用方式：OpenAI 兼容 REST（`api.groq.com/openai/v1`）+ 官方 SDK（Python/Node 等）
- 沙箱可跑：是，纯 HTTPS API
- 出处：https://blog.laozhang.ai/en/posts/groq-api-free-tier ；https://www.anchorterminal.com/tools/groq-speech-to-text ；https://apio.sh/apis/groq-speech-to-text

### 3.2 Deepgram
- 免费口径：新账号**一次性 $200 额度、免绑卡**；官方 FAQ 称不过期（注：个别第三方文章称促销额度 1 年过期，与官方口径冲突，以官方 FAQ 为准、到账后在控制台复核）
- 付费价：Nova-3 预录 $0.0043/分钟 ≈ $0.258/小时 → $200 约 43,000 分钟 ≈ 716 小时
- 中文：Nova-3 Multilingual 覆盖 60+ 语种含普通话；中文精度口径未见官方中文基准，标**未核实**（英文是其主场）
- 英文：强项，第一梯队，自带说话人分离/智能格式
- 要什么 key：Deepgram 账号 API key
- 调用方式：REST（文件/URL）+ WebSocket 流式，官方 SDK
- 沙箱可跑：是
- 出处：https://deepgram.com/pricing?ps_partner_key=Y29sb3JtYW5nb2xlZTk4MzU&ps_xid=WliiExMdHTl0bx&gsxid=WliiExMdHTl0bx&gspk=Y29sb3JtYW5nb2xlZTk4MzU ；https://www.activepieces.com/blog/deepgram-api-free-credit-pricing-limits-and-errors

### 3.3 AssemblyAI
- 免费口径：免绑卡免费层；官方定价 FAQ 称最高 **185 小时预录 + 333 小时流式**（多家二手源折算为约 $50 起步额度；FAQ 未写月度重置，按一次性额度规划）
- 付费价：Universal-2 $0.15/小时（99 语种）、新旗舰 STT-3.7 $0.21/小时（32 语种）
- 中文：Universal-2 含中文；STT-3.7 的 32 语种含中文（官方口径）
- 英文：强项
- 要什么 key：AssemblyAI 账号 API key
- 调用方式：REST 异步 + SDK，自带说话人分离等附加项（部分另收费）
- 沙箱可跑：是
- 出处：https://www.assemblyai.com/blog/the-top-free-speech-to-text-apis-and-open-source-engines ；https://stacksfree.com/blog/free-speech-to-text-apis-2026-deepgram-assemblyai-groq/

### 3.4 Gladia
- 免费口径：**每月 10 小时免费（循环重置）+ 新账号 €50 一次性额度（1 年有效）**，免绑卡；免费层并发 3 个异步任务/1 路实时
- 付费价：异步 $0.61/小时（Solaria-1）；新模型 Solaria-3 文件转写 €0.16/小时起
- 中文：100+ 语种含中文，支持语码转换（中英混读）
- 英文：强
- 要什么 key：Gladia 账号 API key
- 调用方式：REST + Python/Node SDK；免费层数据可能用于训练（付费层默认不用），敏感内容注意
- 沙箱可跑：是
- 出处：https://apio.sh/apis/gladia ；https://cozzo.io/tools/gladia ；https://www.gladia.io/blog/deepgram-pricing

### 3.5 OpenAI（Whisper API / gpt-transcribe）
- 免费口径：**无免费层**，转写 API 纯按量付费（新账号的通用试用额度政策未在定价页单列，标未核实）
- 价格：现行主力 `gpt-transcribe` $0.0045/分钟（$0.27/小时）；`whisper-1` $0.006/分钟（$0.36/小时）**已弃用，2027-02-26 下线**，别再新接 whisper-1
- 中文/英文：均强（Whisper 系 + GPT 系）
- 要什么 key：OpenAI API key + 付费方式（预付费充值/绑卡）；单文件 25 MB 上限
- 调用方式：REST（OpenAI 兼容生态最熟）
- 沙箱可跑：是（有 key 和余额的前提下）
- 出处：https://www.cartesia.ai/learn/openai-whisper-api-pricing ；https://saynota.com/blog/openai-transcription-cost-per-hour

### 3.6 阿里云智能语音交互（ISI）
- 免费口径：新用户 **3 个月试用**：录音文件识别**每 24 小时免费 2 小时**（用完隔 24 小时续）；一句话/实时识别各 2 路免费并发
- 重要坑：免费层任务**24 小时内才返回结果**（付费 3–6 小时），赶时间不能指望免费层
- 价格：商用版按时长计费（本轮未在官方页核到现行单价，标**未核实**）
- 中文：Paraformer 系，中文第一梯队，方言/标点/说话人齐全
- 英文：支持，中等偏上
- 要什么 key：阿里云 AccessKey + 项目 AppKey；录音文件识别只收**可下载的文件 URL**（不支持直传本地文件），沙箱侧要先把音频放到 OSS 等可达地址——有摩擦
- 调用方式：POP API（SubmitTask/GetTaskResult）+ 各语言 SDK
- 另：百炼平台的 paraformer-v2 另有按模型发放的免费额度（第三方课程材料称约 3.6 万秒/月量级，未在官方额度页核实，标**未核实**）
- 沙箱可跑：API 可调，但文件 URL 前置条件使它不适合做沙箱主力
- 出处：https://help.aliyun.com/zh/isi/user-guide/api-reference-2?source=5176.11533457&userCode=9lvxhx3d ；https://www.alibabacloud.com/help/en/isi/user-guide/api-reference-2

### 3.7 腾讯云语音识别（ASR）★国内首选
- 免费口径（官方计费文档，2026-11-19 更新）：开通即发免费资源包、**每月循环**——录音文件识别 **10 小时/月**、实时识别 5 小时/月、一句话识别 5,000 次/月、录音文件识别极速版 5 小时/月、语音流异步识别 5 小时/月；注意**大模型版无免费额度**
- 价格：预付费资源包约 1.5 元/小时起（60 小时包 90 元口径，官方计费文档）
- 中文：微信同源引擎，普通话+多方言，国内第一梯队；支持热词/自学习定制
- 英文：支持（中英混合识别）
- 要什么 key：腾讯云 SecretId/SecretKey + AppID，**需实名**；后付费默认关闭，不用担心偷跑账单
- 调用方式：REST + 多语言 SDK；录音文件识别支持 URL 或 base64 提交（比阿里云少一层文件托管摩擦）
- 沙箱可跑：是，国内直连稳定
- 出处：https://cloud.tencent.com/document/product/1093/35686 ；https://cloud.tencent.com/product/asr?Is=sdk-topnav

### 3.8 讯飞开放平台（语音转写 LFASR）
- 免费口径：控制台可**领取试用时长**（官方文档确认有此机制）；标准试用的确切小时数本轮未在官方页核到，标**未核实**（讯飞会员试用包里出现过「语音转写 5 小时/1 年」的条目，可作量级参考）
- 中文：国内老牌第一梯队，方言与行业词强；默认语种 cn（中英文），en 单独可选
- 英文：可用，非主场
- 要什么 key：讯飞 appid + secret_key，**需实名认证**建应用
- 调用方式：WebAPI（上传→轮询）+ Java 等 SDK；单文件最长 5 小时，自带时间戳/置信度/说话人分离
- 沙箱可跑：是
- 出处：https://www.xfyun.cn/doc/asr/lfasr/Java-SDK.html ；https://www.xfyun.cn/doc/member/trial.html

### 3.9 火山引擎（豆包语音）
- 免费口径（官方产品页）：Doubao-流式语音识别 **20 小时**、Doubao-录音文件识别 **20 小时**试用额度
- 价格：录音文件识别 2.0 **0.8 元/小时**（国内大厂里最低档之一）、流式语音识别 4.5 元/小时（官方产品页）
- 中文：字节自研大模型 ASR，中文短视频/口语场景强
- 英文：支持
- 要什么 key：火山引擎账号（需实名）+ API Key
- 调用方式：REST/SDK（火山方舟及语音控制台）
- 沙箱可跑：是
- 备注：本条数字只采用火山引擎官方产品页；调研中遇到的第三方博客内容未作依据
- 出处：https://www.volcengine.com/product/doubao?from=aigc.izzi.cn

**本块小结**：免费 key 真相——Groq（8 小时/天）与 Gladia（10 小时/月）是海外仅有的「循环免费」；Deepgram/AssemblyAI 是一次性大额度；国内腾讯云每月 10 小时循环最稳，火山 20 小时试用 + 0.8 元/小时续费最便宜，阿里云免费层慢（24 小时返回）且要文件 URL，讯飞免费小时数未核实。

---

## 四、本地开源转写进阶（对照已装的 faster-whisper small）

现状基线：faster-whisper **small** int8 —— 约 0.9–1.3 GB 内存、快于实时（本机冒烟约 0.54×音频时长），但精度是 Whisper 家族中下档，中英文都常出错词。

### 4.1 FunASR / SenseVoice（阿里达摩院开源）★中文升级首选
- 内容：FunASR 工具包（约 15.2k stars，funasr 1.4.16 持续更新）+ SenseVoiceSmall（234M 参数，中/粤/英/日/韩，非自回归）+ Paraformer-zh（220M，6 万小时中文训练）+ 标点（ct-punc）、VAD（fsmn-vad）、说话人（cam++）全套流水线
- 速度/资源：第三方在 4 vCPU 无 GPU 机器实测 SenseVoice small **35× 实时、峰值内存约 0.5 GB**——比 whisper-small 快一个量级还省内存；另有 GGUF 单二进制运行时，免 Python 环境
- 中文：为中文而生（工业语料训练、自带标点恢复与时间戳），中文 CER 口径明显优于 Whisper small/base 档；Fun-ASR-Nano（800M）还覆盖 7 种方言/26 种口音
- 英文：SenseVoice 含英文，但英文精度不是其卖点，英文主力仍走 Whisper 系
- 沙箱可跑：**是，且是本机最合算的升级**（0.5 GB 内存、CPU 友好）；模型从 ModelScope/HF 下载
- 出处：https://juejin.cn/post/7617763599541026851 ；https://www.zhouruolin.cn/archives/funasr ；https://docs.opencaptions.app/project/speech-model-benchmarks/

### 4.2 faster-whisper large-v3-turbo（英文/多语种升级档）
- 内容：Whisper large-v3 的蒸馏加速版（0.81B），精度接近 large-v3、速度快数倍
- 资源（CPU int8）：内存约 1.9–2.8 GB；第三方实测 8 核 CPU 约 0.89 RTF（近实时）、4 vCPU Xeon 约 4.2–4.7× 实时（不同机器差异大）；本沙箱（共享 CPU 约 1.5 核）预估 1–3× 实时量级，标**推算未实测**
- 中文：Whisper 系中文可用，CER 约 7.5%（第三方多语基准，电影对白集）
- 英文：接近 large-v3 的第一梯队精度
- 沙箱可跑：是（内存够），长课要接受近实时的耗时
- 出处：https://www.bigiron.cc/guides/qwen3-asr-vs-whisper-on-a-homelab-measured ；https://docs.opencaptions.app/project/speech-model-benchmarks/ ；https://www.rakibulinux.com/blogs/faster-whisper-docker-transcription-api

### 4.3 faster-whisper large-v3 本体（不推荐上沙箱 CPU）
- 资源（CPU int8）：内存 3.6–7.8 GB（不同实测口径），8 核 CPU 上 RTF 约 1.43（**慢于实时**），另一实测 0.4× 速度、峰值 4.3 GB；且有实测记录 int8 下偶发整段幻觉文本
- 对照本沙箱：总内存约 8 GB、当时可用约 3.6 GB、共享 CPU 约 1.5 核——**内存会顶格、速度比实时还慢**，只适合短音频精转，不适合当管线默认档
- 出处：https://www.bigiron.cc/guides/qwen3-asr-vs-whisper-on-a-homelab-measured ；https://docs.opencaptions.app/project/speech-model-benchmarks/

### 4.4 WhisperX（要词级时间戳/说话人时才上）
- 内容：faster-whisper 后端 + wav2vec2 强制对齐（真词级时间戳）+ pyannote 说话人分离；当前 PyPI 3.8.6（2026-05）
- 代价：依赖重（torch 系），说话人分离要 Hugging Face token 并接受 pyannote 门控模型协议；它提升的是**时间戳与说话人**，不是识别精度本身
- 沙箱可跑：可装，但在本机资源下只建议配 turbo/small 档模型用
- 出处：https://github.com/m-bain/whisperX ；https://sumguy.com/faster-whisper-vs-whisperx/

**精度升级路线（一句结论）**：沙箱 CPU 现实下，本地默认档应从 whisper-small 换成 **SenseVoice（中文课）+ large-v3-turbo（英文/多语课）** 双档，large-v3 本体不上沙箱；要词级时间戳/分说话人再叠 WhisperX；真正的大批量高精度长课，优先扔云端 Groq 的 large-v3（免费额度内），别在沙箱 CPU 上硬磨。

---

## 推荐组合（定版三行）

1. **当前零 key 最优解**：YouTube 优先走既有 Grok 池读稿；需源文件时沙箱内试 yt-dlp（Deno + bgutil POT，不保证过墙）或 Invidious 公共实例取字幕；视频号在用户本地用 wx-downloader 下 MP4；所有到手音频统一本地转写——中文 SenseVoice、英文/多语 faster-whisper large-v3-turbo，small 只留作快速预览。
2. **用户给 key 后的最优解**：第一优先 **Groq key**（免费 8 小时音频/天、large-v3 原生精度、OpenAI 兼容接口、沙箱直调、免绑卡）；第二梯队 Deepgram $200 一次性额度（≈700 小时，英文强）与腾讯云（每月 10 小时循环、中文强、国内直连）；火山 20 小时试用 + 0.8 元/小时作国内低价续费后备。
3. **视频号专用解**：主用 **QinGeneral/wx-downloader**（元宝完整 Cookie 登录、作者实测下载成功、PyPI 可装、自带 Agent Skill；首次登录需用户在本地浏览器扫码完成）；免登录备选 Bearshineliu 版（匿名 cookie，但仓龄不足一月、稳定性未核实）；下好的 MP4 直接喂本地 SenseVoice 出逐字稿，需要截图位时用 ffmpeg 按时间戳抽帧。
