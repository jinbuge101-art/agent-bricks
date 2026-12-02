#!/usr/bin/env python3
"""Grok 看在线视频 · 包装脚本（积木 grok-video-read）。

按定版问法模板（见同目录 prompts.md，定版依据 RESEARCH.md 的问法矩阵）
调池子 ask（grok_pool_ask.py，fast/grok-3，每问 1 条 fast）直读视频链接，
输出逐字稿 / 拆解。X 帖链接与 YouTube 链接共用模板，不分叉。

用法：
  python3 grok_video_read.py <视频链接> [--mode transcript|breakdown]

模式：
  transcript  极简逐字稿版（V4 定版）：只要逐字稿。若本轮被拒/空答
              （X 路常见失败形态），自动转拆解版重试一次并在 stderr 标注。
  breakdown   拆解版（V1 定版，默认）：逐字稿 + 按时间顺序画面拆解。

已知失败形态（RESEARCH.md 实测）：工具未触发时可能只返回工具调用卡
（空答）、诚实拒绝、或拿帖子文字编造。本脚本会剥掉工具卡块并识别
拒绝/空答；编造无法自动识别，产出必须按 BRICK.md 核验纪律抽查。

安全：只经 grok_pool_ask.py 调用，sso 只在 worker 内存过，本脚本不碰凭证。
"""
import argparse
import re
import subprocess
import sys

ASK = "/home/hatch/workspace/x-takeover/grok_pool_ask.py"

TRANSCRIPT_TEMPLATE = "请观看这个视频：{url} 只输出视频中说话/演唱内容的逐字稿，不要输出其他任何内容。"
BREAKDOWN_TEMPLATE = ("请观看这个视频：{url} 请给出视频中说话/演唱内容的逐字稿，"
                      "并按时间顺序拆解画面内容（出镜人物、场景、动作、画面中出现的字幕文字）。")

CARD_RE = re.compile(r"<xai:tool_usage_card>.*?</xai:tool_usage_card>", re.S)
REFUSAL_MARKERS = ("无法提供", "无法确认", "无法观看", "无法获取",
                   "无法转录", "不能提供", "无法从帖子中获取")


def clean(text):
    return CARD_RE.sub("", text).strip()


def ask(prompt):
    p = subprocess.run([sys.executable, ASK, "ask", prompt],
                       capture_output=True, text=True, timeout=300)
    return clean(p.stdout)


def looks_failed(ans):
    if len(ans) < 20:
        return True
    return len(ans) < 200 and any(m in ans for m in REFUSAL_MARKERS)


def main():
    ap = argparse.ArgumentParser(description="Grok 直读在线视频（逐字稿/拆解）")
    ap.add_argument("url", help="X 帖链接或 YouTube 链接")
    ap.add_argument("--mode", choices=["transcript", "breakdown"],
                    default="breakdown")
    args = ap.parse_args()

    if args.mode == "transcript":
        ans = ask(TRANSCRIPT_TEMPLATE.format(url=args.url))
        if looks_failed(ans):
            print("[grok-video-read] 逐字稿版未产出（拒绝/空答），自动转拆解版重试一次",
                  file=sys.stderr)
            ans = ask(BREAKDOWN_TEMPLATE.format(url=args.url))
            print("[grok-video-read] 以下为拆解版结果（内含逐字稿部分）", file=sys.stderr)
    else:
        ans = ask(BREAKDOWN_TEMPLATE.format(url=args.url))
        if looks_failed(ans):
            print("[grok-video-read] 警告：本轮未产出有效内容（工具未触发/被拒），"
                  "建议重跑一次；若重跑给出自信满满的拆解，按核验纪律抽查后再用",
                  file=sys.stderr)
    print(ans)
    return 0


if __name__ == "__main__":
    sys.exit(main())
