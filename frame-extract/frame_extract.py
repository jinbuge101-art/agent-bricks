#!/usr/bin/env python3
"""frame-extract: union frame extraction for video-reading pipelines.

Default strategy (per research verdict, investigation #74, 2026-12-02):
    scene-change frames  UNION  low-frequency floor frames  UNION  first/last
Bare scene-threshold extraction is FORBIDDEN as the default: it misses
small-area changes (a 2.8%-of-frame object swap scores 0.066) and gradual
transitions (per-frame score <=0.06). The floor frames are what catch those.
The original author's 0.08 threshold is an aggressive low; production
balance is 0.25-0.3 with a floor every 5s (both adjustable).

Usage:
  python3 frame_extract.py VIDEO [--out DIR]
      [--scene-threshold 0.3] [--floor-interval 5]
      [--dedup 0.5] [--strategy union|fps1|scene] [--max-width PX]
      [--format jpg|png]
  --strategy fps1 : legacy fixed 1fps fallback (kept deliberately)
  --strategy scene: comparison only, prints a warning (not for production)

Outputs (out dir, default ./frames-<video-stem>/):
  frame_0001_t0000.00s.jpg ... sequential, timestamp in filename
  frames.json - {video, duration, fps, strategy, params,
                 counts{scene, floor, first_last, total, baseline_1fps},
                 frames[{file, time, sources}]}
Exit codes: 0 ok / 2 bad args or missing input / 3 ffmpeg failure / 4 no frames
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

SHOWINFO_TIME = re.compile(r"pts_time:\s*([0-9]+(?:\.[0-9]+)?)")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    p = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=avg_frame_rate,r_frame_rate,width,height,duration",
             "-show_entries", "format=duration", "-of", "json", path])
    if p.returncode != 0:
        return None
    try:
        d = json.loads(p.stdout)
        st = d["streams"][0]
        # video-stream duration wins: format duration can be the longer audio
        # track, which puts "last frame" seeks past the final video frame
        dur = float(st.get("duration") or d["format"]["duration"])
        rate = st.get("avg_frame_rate") or st.get("r_frame_rate") or "0/1"
        num, den = rate.split("/")
        fps = float(num) / float(den) if float(den) else 0.0
        return {"duration": dur, "fps": fps, "width": st.get("width"), "height": st.get("height")}
    except Exception:
        return None


def extract_scene(video, threshold, tmpdir, fmt, max_width):
    """Scene pass: select gt(scene,T) + showinfo for timestamps."""
    out_pat = os.path.join(tmpdir, "scene_%05d." + fmt)
    vf = "select='gt(scene\\,%.4f)',showinfo" % threshold
    if max_width:
        vf += ",scale='min(%d\\,iw)':-2" % max_width
    p = run(["ffmpeg", "-hide_banner", "-i", video, "-vf", vf,
             "-vsync", "vfr", "-q:v", "3", out_pat])
    times = [float(m.group(1)) for m in SHOWINFO_TIME.finditer(p.stderr or "")]
    files = sorted(f for f in os.listdir(tmpdir) if f.startswith("scene_"))
    pairs = []
    for i, fn in enumerate(files):
        t = times[i] if i < len(times) else None
        pairs.append((t, os.path.join(tmpdir, fn)))
    return pairs, p.returncode


def extract_at_times(video, times, tmpdir, tag, fmt, max_width):
    """Extract single frames at given times via -ss before -i (fast seek)."""
    out = []
    for i, t in enumerate(times):
        fn = "%s_%05d.%s" % (tag, i, fmt)
        fp = os.path.join(tmpdir, fn)
        vf = []
        if max_width:
            vf = ["-vf", "scale='min(%d,iw)':-2" % max_width]
        p = run(["ffmpeg", "-hide_banner", "-loglevel", "error",
                 "-ss", "%.3f" % t, "-i", video,
                 "-frames:v", "1", "-q:v", "3"] + vf + [fp])
        if p.returncode == 0 and os.path.exists(fp) and os.path.getsize(fp) > 0:
            out.append((t, fp))
    return out


def extract_fps1(video, tmpdir, fmt, max_width):
    out_pat = os.path.join(tmpdir, "fps1_%05d." + fmt)
    vf = "fps=1"
    if max_width:
        vf += ",scale='min(%d,iw)':-2" % max_width
    p = run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", video,
             "-vf", vf, "-q:v", "3", out_pat])
    files = sorted(f for f in os.listdir(tmpdir) if f.startswith("fps1_"))
    return [(float(i), os.path.join(tmpdir, f)) for i, f in enumerate(files)], p.returncode


def main(argv=None):
    ap = argparse.ArgumentParser(description="Union frame extraction: scene + floor + first/last (default).")
    ap.add_argument("video")
    ap.add_argument("--out", default=None)
    ap.add_argument("--scene-threshold", type=float, default=0.3,
                    help="scene score threshold 0-1 (default 0.3; production range 0.25-0.3)")
    ap.add_argument("--floor-interval", type=float, default=5.0,
                    help="floor frame every N seconds (default 5)")
    ap.add_argument("--dedup", type=float, default=0.5,
                    help="merge candidates closer than N seconds (default 0.5)")
    ap.add_argument("--strategy", choices=["union", "fps1", "scene"], default="union")
    ap.add_argument("--max-width", type=int, default=None)
    ap.add_argument("--format", choices=["jpg", "png"], default="jpg")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.video):
        print("ERROR: video not found: %s" % args.video, file=sys.stderr)
        return 2
    if not (0.0 < args.scene_threshold < 1.0):
        print("ERROR: --scene-threshold must be in (0,1)", file=sys.stderr)
        return 2
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        print("ERROR: ffmpeg/ffprobe not on PATH", file=sys.stderr)
        return 3
    info = probe(args.video)
    if not info:
        print("ERROR: ffprobe failed on %s" % args.video, file=sys.stderr)
        return 3
    dur = info["duration"]
    stem = os.path.splitext(os.path.basename(args.video))[0]
    out_dir = args.out or os.path.join(os.getcwd(), "frames-" + stem)
    os.makedirs(out_dir, exist_ok=True)

    if args.strategy == "scene":
        print("WARNING: scene-only extraction is comparison-only; it misses small-area "
              "changes and gradual transitions. Production default is union.", file=sys.stderr)

    candidates = []  # (time, source, filepath)
    counts = {"scene": 0, "floor": 0, "first_last": 0}
    with tempfile.TemporaryDirectory() as td:
        if args.strategy in ("union", "scene"):
            pairs, rc = extract_scene(args.video, args.scene_threshold, td, args.format, args.max_width)
            if rc != 0 and not pairs:
                # ffmpeg 8.x exits nonzero when select() passes zero frames
                # ("nothing was written") - for union that is a legitimate
                # outcome (floor frames still cover), not a failure.
                if args.strategy == "scene":
                    print("ERROR: scene pass selected zero frames", file=sys.stderr)
                    return 4
                print("note: scene pass selected zero frames; floor frames will cover", file=sys.stderr)
                pairs = []
            for t, fp in pairs:
                if t is None:
                    continue
                candidates.append((t, "scene", fp))
                counts["scene"] += 1
        if args.strategy == "union":
            floor_times = []
            t = 0.0
            while t < dur:
                floor_times.append(round(t, 3))
                t += args.floor_interval
            for t, fp in extract_at_times(args.video, floor_times, td, "floor", args.format, args.max_width):
                candidates.append((t, "floor", fp))
                counts["floor"] += 1
            ends = [(0.0, "first"), (max(dur - 0.15, 0.0), "last")]
            for t, tag in ends:
                got = extract_at_times(args.video, [t], td, tag, args.format, args.max_width)
                for tt, fp in got:
                    candidates.append((tt, tag, fp))
                    counts["first_last"] += 1
        if args.strategy == "fps1":
            pairs, rc = extract_fps1(args.video, td, args.format, args.max_width)
            if rc != 0 and not pairs:
                print("ERROR: fps1 pass failed", file=sys.stderr)
                return 3
            for t, fp in pairs:
                candidates.append((t, "fps1", fp))
            counts["floor"] = len(pairs)

        if not candidates:
            print("ERROR: no frames extracted", file=sys.stderr)
            return 4

        # union + dedup: sort by time; within dedup window keep one frame,
        # priority scene > first/last > floor (scene frames carry the change)
        prio = {"scene": 0, "first": 1, "last": 1, "floor": 2, "fps1": 2}
        candidates.sort(key=lambda c: (c[0], prio.get(c[1], 9)))
        merged = []
        for t, src, fp in candidates:
            if merged and (t - merged[-1]["time"]) < args.dedup:
                if src not in merged[-1]["sources"]:
                    merged[-1]["sources"].append(src)
                # prefer the scene frame's image inside the window
                if prio.get(src, 9) < prio.get(merged[-1]["_best_src"], 9):
                    merged[-1]["file_src"] = fp
                    merged[-1]["_best_src"] = src
                continue
            merged.append({"time": round(t, 3), "sources": [src],
                           "file_src": fp, "_best_src": src})

        frames_meta = []
        for i, m in enumerate(merged, 1):
            name = "frame_%04d_t%07.2fs.%s" % (i, m["time"], args.format)
            shutil.copyfile(m["file_src"], os.path.join(out_dir, name))
            frames_meta.append({"file": name, "time": m["time"], "sources": m["sources"]})

    manifest = {
        "video": os.path.abspath(args.video),
        "duration": round(dur, 3),
        "fps": round(info["fps"], 3),
        "width": info["width"], "height": info["height"],
        "strategy": args.strategy,
        "params": {"scene_threshold": args.scene_threshold,
                   "floor_interval": args.floor_interval,
                   "dedup": args.dedup, "max_width": args.max_width},
        "counts": {"scene_candidates": counts["scene"], "floor_candidates": counts["floor"],
                   "first_last": counts["first_last"], "total": len(frames_meta),
                   "baseline_1fps": int(math.ceil(dur))},
        "frames": frames_meta,
    }
    with open(os.path.join(out_dir, "frames.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("frame-extract: strategy=%s total=%d (scene cand=%d, floor cand=%d, baseline 1fps=%d) -> %s"
          % (args.strategy, len(frames_meta), counts["scene"], counts["floor"],
             manifest["counts"]["baseline_1fps"], out_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
