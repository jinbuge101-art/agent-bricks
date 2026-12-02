# x-read 冒烟记录 · 2026-12-02

执行：本聊（049f74ff），环境：沙箱本机，x_read.py v1.0 当日建成后实跑。

| # | 样本 | 命令要点 | 结果 | 耗时 |
|---|------|----------|------|------|
| 1 | 长文 Article：@CopperForgeAI 2121789309976252661 | auto，--skip-pool --skip-browser | PASS exit 0；posts=1，body 11,755 字（池子版 11,821 字同量级互证），diagnostics 全绿（chain_ok、uncompleted_longform=0） | 约 24s |
| 2 | 串文+长文：2127324076742242780（裸 ID 输入） | auto，--skip-pool --skip-browser | PASS exit 0；作者自动发现 Stellakjbk（新增 author-discovery 步验通），posts=3，content.md 16,699 字节含引用链全文，diagnostics 全绿 | 约 16s |
| 3 | 单帖：@gaoyy9 2127389144347484263 | --mode post，--skip-pool --skip-browser | PASS exit 0；posts=1，216 字 | 约 4s |
| 4 | 回退-池子：同 #3 改 --mode comments | --skip-browser，pool-accounts 2 | PASS exit 0；路由 x_thread → grok_pool_read 自动触发，池子 #1 号 grok-3 命中，pool 段在 result.json 中标注「转述未逐条核验」 | 约 56s |
| 5 | 阴性双通道：不存在的 ID 1999999999999999999 | --skip-browser，pool-accounts 1 | PASS exit 3；x_thread rc=3（syndication 不可用）+ 池子回答无效被自判（79 字）+ fxWriter 403，两路独立失败才下「不可用」，report.md 逐路留证 | 约 32s |
| 6 | 阴性单通道：同 #5 但 --skip-pool --skip-browser | 只剩 x_thread 一路 | PASS exit 4（证据不足、不下阴性结论），与 exit 3 语义区分验通 | 约 8s |
| 7 | 参数错：not-a-url | — | PASS exit 2，stderr 明示无法解析 | 即时 |
| 8 | --help | — | PASS，argparse 正常输出 | 即时 |

未验项（如实）：
- x_browser 登录态回退（第 3 路）本轮未实跑：样本 1–3 正文均由第 1 路拿全，未触发；触发条件与 PYTHONPATH 注入已按 AGENTS 12-02 实测口径编码，待首个受限帖真实任务时补验并回填本文件。
- mode=video 的 fxtwitter 直链步未实跑（本轮无视频样本），待真实视频帖补验。
- 三处同步（Drive/GitHub 验 sha）未做：按总表口径标「待验」，不算全量交付，与盘点口径一致先报日记。
