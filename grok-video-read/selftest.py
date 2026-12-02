#!/usr/bin/env python3
"""grok-video-read 积木自测：一条命令复测「定版问法还灵不灵」。

跑法：python3 selftest.py
- 对 samples.json 里两个样本各调一次 grok_video_read.py（样本甲走
  breakdown、样本乙走 transcript，即各自测模式），共 2 次池子 ask。
- 自动判分：逐字稿命中（归一化后子串匹配）>= GT 条目 75%，且编造
  标记命中 <= 1 条，单样本 PASS；两样本都 PASS 打印 SELFTEST PASS。
- 样本甲经池子路本就抖动（V1 拆解版历史 3 战 1 成，见 RESEARCH.md）：
  甲 FAIL 先重跑一次再下结论，不要单凭一次 FAIL 判定积木失效；
  乙（YouTube 字幕轨）应稳定 PASS，乙 FAIL 才是真漂移信号。
退出码：0 = PASS，1 = FAIL。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WRAPPER = os.path.join(HERE, "grok_video_read.py")
SAMPLES = os.path.join(HERE, "samples.json")
CARD_RE = re.compile(r"<xai:tool_usage_card>.*?</xai:tool_usage_card>", re.S)


def norm(s):
    return re.sub(r"\s+", "", s).lower()


def score(sample, answer):
    na = norm(CARD_RE.sub("", answer))
    hits = [t for t in sample["transcript_items"] if norm(t) in na]
    fabs = [m for m in sample["false_markers"] if norm(m) in na]
    need = -(-len(sample["transcript_items"]) * 3 // 4)  # ceil(75%)
    ok = len(hits) >= need and len(fabs) <= 1
    return ok, hits, fabs, need


def main():
    with open(SAMPLES, encoding="utf-8") as f:
        data = json.load(f)
    all_ok = True
    for s in data["samples"]:
        try:
            p = subprocess.run([sys.executable, WRAPPER, s["url"],
                                "--mode", s["selftest_mode"]],
                               capture_output=True, text=True, timeout=600)
            ans = p.stdout
        except subprocess.TimeoutExpired:
            ans = ""
        ok, hits, fabs, need = score(s, ans)
        all_ok = all_ok and ok
        print("[%s] 样本%s (%s, mode=%s): 逐字稿命中 %d/%d（需>=%d） 编造标记 %d 条%s -> %s"
              % ("PASS" if ok else "FAIL", s["id"], s["kind"], s["selftest_mode"],
                 len(hits), len(s["transcript_items"]), need, len(fabs),
                 ("：" + "、".join(fabs)) if fabs else "",
                 "PASS" if ok else "FAIL"))
        if not ok:
            print("    未命中条目：%s" % "、".join(
                t for t in s["transcript_items"] if norm(t) not in norm(ans)))
    print("SELFTEST " + ("PASS" if all_ok else "FAIL"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
