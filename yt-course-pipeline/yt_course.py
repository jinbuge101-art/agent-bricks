#!/usr/bin/env python3
"""YouTube 课程处理管线 · 编排脚本（积木 yt-course-pipeline）。

只做编排与状态，不重写池子内部逻辑：
- init   建课程文件夹 + meta.json + ledger.md 骨架
- fetch  调 grok-video-read 积木取稿，落盘 transcript-raw.md
- status 读某集目录，列各步完成状态（查文件存在性 + 台账状态段）

用法：
  python3 yt_course.py init <视频ID> [--url <链接>] [--title <标题>] [--channel <频道>]
  python3 yt_course.py fetch <视频ID> [--url <链接>] [--mode transcript|breakdown]
  python3 yt_course.py status <视频ID>
  全局参数 --base <课程库根目录>（默认 ~/workspace/youtube-courses）

纪律：本脚本不碰凭证、不直接调池子；取稿只经 grok_video_read.py。
产出落盘后，验稿/摘要/落地方案/衍生产物仍按 BRICK.md 与 DERIVATIVES.md
由各执行者分步完成，并回填台账。
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_BASE = Path.home() / "workspace" / "youtube-courses"
FETCHER = Path.home() / "workspace" / "bricks" / "grok-video-read" / "grok_video_read.py"

# 步骤 -> (判定文件, 显示名)。文件存在即视为该步已产出（内容质量以台账/VERIFY 为准）。
STEPS = [
    ("meta", "meta.json", "建档 meta"),
    ("fetch", "transcript-raw.md", "取稿 transcript-raw"),
    ("verify", "VERIFY.md", "验稿 VERIFY"),
    ("digest", "digest.md", "摘要 digest.md"),
    ("digest_html", "digest.html", "呈现 digest.html"),
    ("plan_grok", "plan-grok.md", "落地方案·Grok 原稿"),
    ("plan_gpt", "plan-gpt.md", "落地方案·GPT 原稿"),
    ("plan_final", "plan-final.md", "落地方案·定版"),
    ("plan_html", "plan-final.html", "落地方案·HTML"),
    ("ledger", "ledger.md", "台账 ledger"),
]

LEDGER_TEMPLATE = """# 台账 · {vid}

## 视频基本信息
- 标题：{title}
- 频道：{channel}
- 链接：{url}
- 视频 ID：{vid}
- 时长：未取到
- 语言：待填
- 字幕情况：待查

## 来源
- 链接由用户于 {date} 提供
- 所属课程/合集：待归类

## 处理记录
- （取稿后回填：路线、账号序号、问法定版号、耗时、消耗 fast）

## 验稿记录
- （验稿后回填：方法、抽查段数、差异点、已知瑕疵）

## 落地方案
- （如触发：双咨询账号、会话名、定版文件、待核实项）

## 衍生产物
- （按 DERIVATIVES.md 菜单按需触发，逐项登记：产物、执行者、文件、日期）

## 上下文
- 续聊会话名：yt-{vid}（首次追问时创建，走 grok_pool_ask --session 回放式续聊）
- 上下文载体：本地逐字稿 + 会话历史文件（池子号本身不落库）

## 文件位置
- 本地目录：{folder}/
- Google Drive：待同步
- 其他备份：无

## 状态
- 取稿 ⏳ / 验稿 ⏳ / 摘要 ⏳ / 呈现 ⏳
- 待办：取稿
"""


def course_dir(base: Path, vid: str) -> Path:
    return base / vid


def cmd_init(args) -> int:
    folder = course_dir(args.base, args.video_id)
    if folder.exists() and any(folder.iterdir()):
        print(f"[init] 目录已存在且非空，拒绝覆盖：{folder}", file=sys.stderr)
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M %Z").strip()
    url = args.url or f"https://www.youtube.com/watch?v={args.video_id}"
    meta = {
        "video_id": args.video_id,
        "url": url,
        "title": args.title or "",
        "channel": args.channel or "",
        "duration": None,
        "processed_at": now,
        "pipeline": {},
        "files": ["meta.json", "ledger.md"],
    }
    (folder / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    ledger = LEDGER_TEMPLATE.format(
        vid=args.video_id, title=args.title or "待填",
        channel=args.channel or "待填", url=url,
        date=datetime.now().strftime("%Y-%m-%d"), folder=folder)
    (folder / "ledger.md").write_text(ledger, encoding="utf-8")
    print(f"[init] 已建课程文件夹：{folder}")
    print(f"[init] 骨架文件：meta.json, ledger.md")
    print(f"[init] 续聊会话名：yt-{args.video_id}")
    print(f"[init] 下一步：python3 yt_course.py fetch {args.video_id}")
    return 0


def cmd_fetch(args) -> int:
    folder = course_dir(args.base, args.video_id)
    if not folder.exists():
        print(f"[fetch] 目录不存在，先 init：{folder}", file=sys.stderr)
        return 1
    url = args.url
    meta_path = folder / "meta.json"
    if not url and meta_path.exists():
        url = json.loads(meta_path.read_text(encoding="utf-8")).get("url")
    if not url:
        print("[fetch] 无链接可用：meta.json 缺 url 且未传 --url", file=sys.stderr)
        return 1
    if not FETCHER.exists():
        print(f"[fetch] 取稿积木不存在：{FETCHER}", file=sys.stderr)
        return 1
    out_path = folder / "transcript-raw.md"
    if out_path.exists() and not args.force:
        print(f"[fetch] transcript-raw.md 已存在，加 --force 才重取：{out_path}",
              file=sys.stderr)
        return 1
    print(f"[fetch] 调 grok_video_read.py --mode {args.mode} 取稿：{url}")
    p = subprocess.run(
        [sys.executable, str(FETCHER), url, "--mode", args.mode],
        capture_output=True, text=True, timeout=600)
    if p.stderr.strip():
        print(p.stderr.strip(), file=sys.stderr)
    text = p.stdout.strip()
    if p.returncode != 0 or len(text) < 20:
        print(f"[fetch] 取稿失败（exit={p.returncode}，产出 {len(text)} 字）。"
              "按 BRICK 纪律：失败形态先记录，换问法/换通道复核后再下结论；"
              "不落盘、不冒充成功。", file=sys.stderr)
        return 2
    header = (f"<!-- 取稿：grok-video-read --mode {args.mode}，"
              f"{datetime.now().strftime('%Y-%m-%d %H:%M')}，源 {url} -->\n\n")
    out_path.write_text(header + text + "\n", encoding="utf-8")
    print(f"[fetch] 已落盘：{out_path}（{len(text)} 字）")
    print("[fetch] 下一步：按 grok-video-read 核验纪律做验稿（双问法交叉），写 VERIFY.md 并回填台账。")
    return 0


def cmd_status(args) -> int:
    folder = course_dir(args.base, args.video_id)
    if not folder.exists():
        print(f"[status] 目录不存在：{folder}", file=sys.stderr)
        return 1
    meta = {}
    meta_path = folder / "meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            meta = {}
    print(f"== {args.video_id} ==")
    if meta.get("title"):
        print(f"标题：{meta['title']}")
    if meta.get("channel"):
        print(f"频道：{meta['channel']}")
    if meta.get("url"):
        print(f"链接：{meta['url']}")
    print(f"目录：{folder}")
    print("步骤状态（按文件存在性判定，质量以台账为准）：")
    done = 0
    for _key, fname, label in STEPS:
        ok = (folder / fname).exists()
        done += ok
        print(f"  [{'x' if ok else ' '}] {label:<28} {fname}")
    extras = sorted(p.name for p in folder.iterdir()
                    if p.is_file() and p.name not in {f for _k, f, _l in STEPS})
    if extras:
        print("其他文件（多为衍生产物，详见台账「衍生产物」段）：")
        for name in extras:
            print(f"  - {name}")
    ledger_path = folder / "ledger.md"
    if ledger_path.exists():
        text = ledger_path.read_text(encoding="utf-8")
        if "## 状态" in text:
            tail = text.split("## 状态", 1)[1].strip().splitlines()
            print("台账状态段：")
            for line in tail:
                if line.strip():
                    print(f"  {line}")
    print(f"进度：{done}/{len(STEPS)} 步有产出文件")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="YouTube 课程管线编排（init/fetch/status）")
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE,
                    help="课程库根目录（默认 ~/workspace/youtube-courses）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="建课程文件夹 + 台账骨架")
    p_init.add_argument("video_id")
    p_init.add_argument("--url")
    p_init.add_argument("--title")
    p_init.add_argument("--channel")
    p_init.set_defaults(fn=cmd_init)

    p_fetch = sub.add_parser("fetch", help="调 grok_video_read 取稿落盘")
    p_fetch.add_argument("video_id")
    p_fetch.add_argument("--url")
    p_fetch.add_argument("--mode", choices=["transcript", "breakdown"],
                         default="transcript")
    p_fetch.add_argument("--force", action="store_true")
    p_fetch.set_defaults(fn=cmd_fetch)

    p_status = sub.add_parser("status", help="列某集各步完成状态")
    p_status.add_argument("video_id")
    p_status.set_defaults(fn=cmd_status)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
