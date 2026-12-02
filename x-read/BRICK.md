# x-read 积木 v1.0 — 读 X 标准入口

一句话：给一个 X 链接，只走这一个入口，拿到全文与落盘路径；选路与回退由脚本按铁律自动完成，调用方不用再记四条路。

2026-12-02 由 Muse 01 按用户「重复动作积木化」立规建成（盘点正本 `~/workspace/bricks-registry/INVENTORY-20261202.md` 第二节）。

## 用途 / 输入 / 输出

```bash
python3 ~/workspace/bricks/x-read/x_read.py <X链接或帖ID> [--mode auto|post|thread|comments|video]
        [--media] [--out <目录>] [--skip-pool] [--skip-browser] [--pool-accounts 3] [--timeout 180]
```

- 输入：status URL（x/twitter/fxtwitter/vxtwitter/oembed 均可）、裸帖 ID、Grok 分享页链接。
- 输出目录（默认 `~/workspace/x-reads/<帖ID>/`）：`content.md`（全文，逐段标来源）、`result.json`（结构化+诊断+路由日志）、`report.md`（走了哪几路/完整度/未核实项）。池子原始产物在 `_pool/` 子目录。
- 退出码：0 全量成功 / 2 参数错 / 3 目标不可用（须 ≥2 路独立失败才许下此结论）/ 4 全路失败但证据不足以下阴性结论 / 5 部分成功（正文全、评论或长文或视频不完整，report 里明示）。

## 路由（auto 模式，写死在代码里）

1. **x_thread syndication 直读**（`custom.x_thread` 连接器）：零成本、权威正文。串文/Article/Note/引用链先走它，看 `diagnostics`（chain_ok、uncompleted_longform）判完整度。
2. **grok_pool_read**（协议池）：仅当第 1 步不完整、或 mode=comments/video 时才跑，补评论线索与图片描述，耗 fast 额度（默认最多试 3 个号）。池子转述的评论一律标「未逐条核验」；正文与数字以第 1 步权威文本为准核对。
3. **x_browser visit**（@MGafger 登录态）：仅当正文仍为空（删/锁/年龄门嫌疑）时才跑；脚本自带轮询等渲染（上限约 60s），不缩短。整路 Something went wrong 时 report 会记 blocked，不要据此断言会话失效。
4. **视频**：mode=video 时加跑 fxtwitter 取 MP4 直链（失败一次即停，不重试）；逐字稿不在本积木，转 `grok-video-read` 积木（命令写在 content.md 末尾）。
5. **分享页**：grok 分享链接不走读取链，转 `x_grok.py share-check`（DOM 判 HAS_CONTINUE_BOX 为唯一判据）。

## 铁律（编码进脚本，不靠人记）

- X 平台 Grok 永不出现在读取回退链里——它只做分析与续聊（10-25 立规：代读烧 20 问/24h 且只回片段）。协议池是生产读帖通道，与 X 平台 Grok 是两回事，不许混称。
- 阴性结论双通道：exit 3 只在 ≥2 条独立路线都失败时返回；单路失败是 exit 4「证据不足」。
- `browser.open` 对 x.com 是死路，本积木不使用。
- 只读：不发帖、不点赞、不关注、不评论。

## 验收方法

冒烟三样本（沿用 x_thread 收编样本集）+ 回退验证，记录在同目录 `SMOKE.md`：
串文样本 5/5 帖全中、Article 样本全文约 17k 字符、单帖样本秒级出正文；回退验证用 --skip-pool/--skip-browser 与不可用 ID 验退出码语义。

## 成本

- x_thread：零成本。grok_pool_read：每成功问答耗 1 条 fast（池子约 100 号 × 30 条/天），auto 模式正文完整时不触发。x_browser：零额度成本，耗时约 30–60s。

## 抽帧策略指针（2026-12-02 增补）
mode=video 拿到视频后如需抽帧配逐字稿，默认走 frame-extract 积木：`python3 ~/workspace/bricks/frame-extract/frame_extract.py <视频文件>`（场景帧 ∪ 5 秒保底 ∪ 首尾帧，frames.json 带时间戳可与逐字稿对读），正本 `~/workspace/bricks/frame-extract/BRICK.md`。
