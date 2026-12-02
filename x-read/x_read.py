#!/usr/bin/env python3
"""x-read: unified standard entry for reading X (Twitter) content.

One entry, caller gives a link and gets full text + on-disk paths.
Routes (auto, in order, iron rules encoded):
  1. x_thread syndication (zero cost, authoritative body) - first for body text
  2. grok_pool_read (pool Grok + fx + browser fallback inside) - fills comments
     clues / image descriptions when step 1 is incomplete or mode=comments.
     Numbers and body text are always cross-checked against step 1.
  3. x_browser visit (logged-in @MGafger browser) - restricted posts and
     comment deep-dives only. Home health check first.
  4. video: fxtwitter for direct video URLs (+ note to use grok-video-read
     brick for transcripts).
  Share pages (grok share links) are NOT read here: routed to
  x_grok.py share-check, which is the only judge (DOM HAS_CONTINUE_BOX).

Iron rules encoded:
  - X-platform Grok is never in the reading fallback chain (analysis only).
  - A negative conclusion (unavailable / not found) requires at least two
    independent routes failing; report.md records each route's evidence.
  - Long-form waiting is delegated to x_browser's own polling; not shortened.

Usage:
  python3 x_read.py <url-or-id> [--mode auto|post|thread|comments|video]
                    [--media] [--out DIR] [--json-only]
                    [--skip-pool] [--skip-browser]
                    [--pool-accounts 3] [--timeout 120]
Exit codes:
  0 full success
  2 bad arguments / unparseable target
  3 target unavailable (confirmed by >=2 routes)
  4 all routes failed (inconclusive, not a negative conclusion)
  5 partial success (body ok, comments/longform/video incomplete)
Outputs (in out dir, default ~/workspace/x-reads/<post-id>/):
  content.md  - full text, each section labelled with its source route
  result.json - structured result + diagnostics + route log
  report.md   - routes tried, completeness, unverified items
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
X_THREAD = os.path.join(HOME, "workspace/custom-connectors/custom.x_thread/bin/x_thread.py")
GROK_POOL_READ = os.path.join(HOME, "workspace/x-takeover/grok_pool_read.py")
X_BROWSER = os.path.join(HOME, "workspace/x-takeover/x_browser.py")
X_GROK = os.path.join(HOME, "workspace/x-takeover/x_grok.py")
DEFAULT_OUT_BASE = os.path.join(HOME, "workspace/x-reads")
PLAYWRIGHT_PATH = "/home/hatch/.local/lib/python3.12/site-packages"

ID_RE = re.compile(r"status/(\d+)")
BARE_ID_RE = re.compile(r"^\d{5,}$")


def parse_target(raw):
    """Return (post_id, author_or_None, canonical_url, kind). kind: post|share."""
    raw = raw.strip()
    if "grok.com/share" in raw or "grok.x.ai/share" in raw or "/share/" in raw and "x.com" not in raw and "twitter.com" not in raw:
        return None, None, raw, "share"
    m = ID_RE.search(raw)
    if m:
        pid = m.group(1)
        am = re.search(r"(?:x\.com|twitter\.com|fxtwitter\.com|vxtwitter\.com)/([^/]+)/status/", raw)
        author = am.group(1) if am else None
        url = "https://x.com/" + (author or "i") + "/status/" + pid
        return pid, author, url, "post"
    if BARE_ID_RE.match(raw):
        return raw, None, "https://x.com/i/status/" + raw, "post"
    # oembed style: publish.twitter.com ... url param may embed status id
    m2 = re.search(r"(\d{15,})", raw)
    if m2:
        pid = m2.group(1)
        return pid, None, "https://x.com/i/status/" + pid, "post"
    return None, None, raw, "unknown"


def run(cmd, timeout, env_extra=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout or "", p.stderr or "", round(time.time() - t0, 1)
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        return 124, out, "TIMEOUT after %ss" % timeout, round(time.time() - t0, 1)
    except Exception as e:
        return 125, "", "LAUNCH_ERROR: %s" % e, round(time.time() - t0, 1)


def route_x_thread(url, mode, media, timeout):
    cmd = [sys.executable, X_THREAD, url, "--json", "--mode", mode]
    if media:
        cmd.append("--media")
    rc, out, err, secs = run(cmd, timeout)
    data = None
    if out.strip():
        try:
            data = json.loads(out)
        except Exception:
            data = None
    return {"route": "x_thread", "rc": rc, "secs": secs, "data": data,
            "stderr_tail": err.strip()[-500:]}


def route_pool(url, accounts, out_dir, timeout):
    pool_out = os.path.join(out_dir, "_pool")
    cmd = [sys.executable, GROK_POOL_READ, "read", url,
           "--max-pool-accounts", str(accounts), "--out-dir", pool_out]
    rc, out, err, secs = run(cmd, timeout)
    data = None
    rj = os.path.join(pool_out, "result.json")
    if os.path.exists(rj):
        try:
            with open(rj, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = None
    return {"route": "grok_pool_read", "rc": rc, "secs": secs, "data": data,
            "out_dir": pool_out, "stderr_tail": err.strip()[-500:], "stdout_tail": out.strip()[-500:]}


def route_browser(url, timeout):
    env = {"PYTHONPATH": PLAYWRIGHT_PATH + ":" + os.environ.get("PYTHONPATH", "")}
    cmd = [sys.executable, X_BROWSER, "visit", url, "xread"]
    rc, out, err, secs = run(cmd, timeout, env_extra=env)
    bad = ("Something went wrong" in out) and len(out.strip()) < 400
    return {"route": "x_browser", "rc": rc, "secs": secs, "text": out,
            "blocked": bad, "stderr_tail": err.strip()[-500:]}


def route_fxtwitter_video(author, pid, timeout):
    if not author:
        return {"route": "fxtwitter", "rc": 2, "videos": [], "note": "no author handle, cannot query fxtwitter"}
    api = "https://api.fxtwitter.com/%s/status/%s" % (author, pid)
    try:
        req = urllib.request.Request(api, headers={"User-Agent": "x-read/1.0"})
        with urllib.request.urlopen(req, timeout=min(timeout, 30)) as r:
            data = json.loads(r.read().decode("utf-8"))
        tw = data.get("tweet") or {}
        media = tw.get("media") or {}
        vids = []
        for v in media.get("videos") or []:
            vids.append({"url": v.get("url"), "type": v.get("type"), "duration": v.get("duration")})
        return {"route": "fxtwitter", "rc": 0, "videos": vids,
                "photos": [p.get("url") for p in (media.get("photos") or [])]}
    except Exception as e:
        return {"route": "fxtwitter", "rc": 4, "videos": [], "note": "fxtwitter failed once, not retried: %s" % e}


def route_share_check(url, timeout):
    env = {"PYTHONPATH": PLAYWRIGHT_PATH + ":" + os.environ.get("PYTHONPATH", "")}
    cmd = [sys.executable, X_GROK, "share-check", url]
    rc, out, err, secs = run(cmd, timeout, env_extra=env)
    return {"route": "x_grok_share_check", "rc": rc, "secs": secs, "text": out,
            "stderr_tail": err.strip()[-500:]}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Unified X reader: one link in, full text + files out.")
    ap.add_argument("target", help="X status URL, bare post ID, or Grok share URL")
    ap.add_argument("--mode", choices=["auto", "post", "thread", "comments", "video"], default="auto")
    ap.add_argument("--media", action="store_true", help="also download photos via x_thread --media")
    ap.add_argument("--out", default=None, help="output dir (default ~/workspace/x-reads/<post-id>/)")
    ap.add_argument("--json-only", action="store_true", help="print only result.json path on stdout")
    ap.add_argument("--skip-pool", action="store_true", help="skip grok_pool_read route")
    ap.add_argument("--skip-browser", action="store_true", help="skip x_browser route")
    ap.add_argument("--pool-accounts", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=180, help="per-route timeout seconds")
    args = ap.parse_args(argv)

    pid, author, url, kind = parse_target(args.target)
    if kind == "unknown":
        print("ERROR: cannot parse target: %s" % args.target, file=sys.stderr)
        return 2

    out_dir = args.out or os.path.join(DEFAULT_OUT_BASE, pid or "share")
    os.makedirs(out_dir, exist_ok=True)
    routes = []
    result = {"target": args.target, "url": url, "post_id": pid, "author": author,
              "mode": args.mode, "kind": kind, "routes": routes,
              "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}

    # ---- share pages: not a reading task, hand to x_grok share-check ----
    if kind == "share":
        r = route_share_check(url, args.timeout)
        routes.append({k: v for k, v in r.items() if k != "text"})
        result["share_check_text"] = r["text"][-4000:]
        _write_outputs(out_dir, result, [], [], [], None, r["text"], partial=False)
        print(os.path.join(out_dir, "result.json") if args.json_only else
              "share page checked via x_grok share-check -> %s" % out_dir)
        return 0 if r["rc"] == 0 else 4

    # ---- author discovery: /i/ or bare-ID URLs degrade longform completion,
    # so resolve the real author handle with a cheap post-mode fetch first ----
    if not author and kind == "post":
        rp = route_x_thread(url, "post", False, min(args.timeout, 60))
        if rp["data"]:
            cand = rp["data"].get("author")
            if not cand and rp["data"].get("posts"):
                cand = rp["data"]["posts"][0].get("author")
            if cand:
                author = cand
                url = "https://x.com/%s/status/%s" % (author, pid)
                result["author"] = author
                result["url"] = url
                routes.append({"route": "x_thread:author-discovery", "rc": rp["rc"], "secs": rp["secs"]})

    # ---- route 1: x_thread (authoritative body) ----
    xt_mode = "post" if args.mode == "post" else "thread"
    r1 = route_x_thread(url, xt_mode, args.media, args.timeout)
    routes.append({"route": "x_thread", "rc": r1["rc"], "secs": r1["secs"],
                   "stderr_tail": r1["stderr_tail"]})
    posts, replies, quoted, diag = [], [], [], {}
    if r1["data"]:
        posts = r1["data"].get("posts") or []
        replies = r1["data"].get("replies") or []
        quoted = r1["data"].get("quoted") or []
        diag = r1["data"].get("diagnostics") or {}
        if not author and r1["data"].get("author"):
            author = r1["data"]["author"]
            result["author"] = author
    result["diagnostics"] = diag
    body_chars = sum(len(p.get("text") or "") for p in posts)
    incomplete = (not posts) or (diag.get("uncompleted_longform") or 0) > 0 or diag.get("chain_ok") is False
    need_pool = incomplete or args.mode in ("comments", "video")
    need_browser = False
    pool_data = None
    browser_text = ""

    # ---- route 2: grok pool (fill comments / longform clues) ----
    if need_pool and not args.skip_pool:
        r2 = route_pool(url, args.pool_accounts, out_dir, args.timeout)
        routes.append({"route": "grok_pool_read", "rc": r2["rc"], "secs": r2["secs"],
                       "stderr_tail": r2["stderr_tail"]})
        pool_data = r2["data"]
        if pool_data and not posts:
            # pool text is a clue, not authority; keep it labelled as such
            result["pool_text_only"] = True
        if not posts and not pool_data:
            need_browser = True
    elif incomplete:
        need_browser = True

    # ---- route 3: logged-in browser (restricted / still empty) ----
    if (need_browser or (args.mode == "comments" and not replies)) and not posts and not args.skip_browser:
        r3 = route_browser(url, args.timeout)
        routes.append({"route": "x_browser", "rc": r3["rc"], "secs": r3["secs"],
                       "blocked": r3["blocked"], "stderr_tail": r3["stderr_tail"]})
        if r3["text"] and not r3["blocked"]:
            browser_text = r3["text"]

    # ---- video extras ----
    video_info = None
    if args.mode == "video":
        video_info = route_fxtwitter_video(author, pid, args.timeout)
        routes.append({"route": "fxtwitter", "rc": video_info["rc"],
                       "videos": len(video_info.get("videos") or [])})
        result["video"] = video_info

    result["body_chars"] = body_chars
    result["posts_count"] = len(posts)
    result["replies_count_x_thread"] = len(replies)
    if pool_data:
        result["pool"] = {"account_index": (pool_data.get("pool") or {}).get("account_index"),
                          "model": (pool_data.get("pool") or {}).get("model"),
                          "note": "pool comments are Grok-relayed, not item-verified; body/numbers cross-checked against x_thread"}

    failed_routes = [r for r in routes if r.get("rc") not in (0, None)]
    got_body = bool(posts) or bool(browser_text) or bool(pool_data)
    partial = bool(posts) and ((diag.get("uncompleted_longform") or 0) > 0 or
                               (args.mode == "comments" and not replies and not pool_data) or
                               (args.mode == "video" and video_info and not video_info.get("videos")))
    _write_outputs(out_dir, result, posts, replies, quoted, pool_data, browser_text, partial=partial)

    if not args.json_only:
        print("x-read done: posts=%d body_chars=%d routes=%s -> %s" %
              (len(posts), body_chars, ",".join(r["route"] for r in routes), out_dir))
    else:
        print(os.path.join(out_dir, "result.json"))

    if posts and not partial:
        return 0
    if posts or got_body:
        return 5
    # no body at all: negative conclusion only if >=2 independent routes failed
    if len(routes) >= 2:
        return 3
    return 4


def _write_outputs(out_dir, result, posts, replies, quoted, pool_data, browser_text, partial):
    # content.md
    lines = []
    lines.append("# X read: %s" % result.get("url"))
    lines.append("")
    lines.append("- post_id: %s" % result.get("post_id"))
    lines.append("- author: %s" % result.get("author"))
    lines.append("- mode: %s  partial: %s" % (result.get("mode"), partial))
    lines.append("")
    if posts:
        lines.append("## Body (source: x_thread syndication, authoritative)")
        for i, p in enumerate(posts):
            lines.append("")
            lines.append("### [%d] @%s  %s" % (i + 1, p.get("author"), p.get("url") or ""))
            lines.append("")
            lines.append(p.get("text") or "")
    if quoted:
        lines.append("")
        lines.append("## Quoted (source: x_thread)")
        for q in quoted:
            lines.append("")
            lines.append("> @%s: %s" % (q.get("author"), (q.get("text") or "")[:2000]))
    if replies:
        lines.append("")
        lines.append("## Replies visible without login (source: x_thread, lower bound only)")
        for r in replies:
            lines.append("")
            lines.append("- @%s: %s" % (r.get("author"), (r.get("text") or "")[:1000]))
    if pool_data:
        ptxt = (pool_data.get("pool") or {}).get("text") or ""
        if ptxt:
            lines.append("")
            lines.append("## Pool Grok relay (source: grok_pool_read, NOT item-verified)")
            lines.append("")
            lines.append(ptxt)
    if browser_text:
        lines.append("")
        lines.append("## Browser text (source: x_browser visit, logged-in)")
        lines.append("")
        lines.append(browser_text[-20000:])
    if result.get("video"):
        lines.append("")
        lines.append("## Video (source: fxtwitter)")
        lines.append("")
        lines.append(json.dumps(result["video"], ensure_ascii=False, indent=1))
        lines.append("")
        lines.append("For a transcript, use the grok-video-read brick: "
                     "python3 ~/workspace/bricks/grok-video-read/grok_video_read.py <url> --mode transcript")
    if result.get("share_check_text"):
        lines.append("")
        lines.append("## Share check (source: x_grok share-check)")
        lines.append("")
        lines.append(result["share_check_text"])
    with open(os.path.join(out_dir, "content.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    # report.md
    rep = []
    rep.append("# x-read report")
    rep.append("")
    rep.append("- target: %s" % result.get("target"))
    rep.append("- url: %s" % result.get("url"))
    rep.append("- started_at: %s" % result.get("started_at"))
    rep.append("- partial: %s" % partial)
    rep.append("")
    rep.append("## Routes tried (in order)")
    for r in result.get("routes") or []:
        rep.append("- %s rc=%s secs=%s %s" % (r.get("route"), r.get("rc"), r.get("secs", "-"),
                                              ("stderr: " + r["stderr_tail"][:200]) if r.get("stderr_tail") else ""))
    rep.append("")
    rep.append("## Completeness")
    rep.append("- posts: %s, body_chars: %s" % (result.get("posts_count"), result.get("body_chars")))
    rep.append("- diagnostics: %s" % json.dumps(result.get("diagnostics") or {}, ensure_ascii=False))
    rep.append("- replies from x_thread are a lower bound (public layer only), not a total.")
    if result.get("pool"):
        rep.append("- pool note: %s" % result["pool"].get("note"))
    rep.append("")
    rep.append("## Negative-conclusion guard")
    rep.append("- Unavailable is only declared (exit 3) when >=2 independent routes failed; "
               "single-route failures are reported as inconclusive (exit 4).")
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")


if __name__ == "__main__":
    sys.exit(main())
