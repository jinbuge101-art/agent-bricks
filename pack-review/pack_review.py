#!/usr/bin/env python3
"""pack-review: whitelist zip assembly + secret scan on the FINAL zip body.

Born from the 2026-10-25 AIDROP v3.3.1 leak (a config file carrying a keyed
RPC URL slipped into a review package; two earlier "scan passed" results
were false because the scan hit the wrong object / a broken extraction).

Discipline encoded (AGENTS 2026-10-25):
  1. Assemble by whitelist only; never zip a whole staging dir blindly.
  2. Scan the final zip artifact itself: member list + full content stream,
     never the staging directory.
  3. Positive control: every secret value must first be proven non-empty and
     findable in its declared source file; a secret that fails the control
     makes the whole run FAIL (the scan would be meaningless).
  4. Any failing step aborts loudly (no &&-chain short-circuit silence):
     exit codes below are the contract.

Usage:
  python3 pack_review.py pack --src DIR --out OUT.zip \
      --allow GLOB [--allow GLOB ...] \
      [--secret-file F ...] [--secret-env NAME ...] [--secret-literal-file F]
      [--patterns] [--report REPORT.json]
  python3 pack_review.py scan --zip OUT.zip \
      [--secret-file F ...] [--secret-env NAME ...] [--patterns]

  --secret-file F       file whose sensitive VALUES are extracted by key name
                        (lines like KEY=value with KEY matching *KEY*/*TOKEN*/
                        *SECRET*/*PASSWORD*/*AUTH* etc.) - values never printed
  --secret-literal-file F  one literal secret value per line (never printed)
  --patterns            also scan for generic secret shapes (private keys,
                        ghp_/sk-/AKIA tokens, keyed RPC URLs)

Exit codes:
  0 clean / packed and clean
  2 bad arguments or missing inputs
  3 positive-control failure (scan not trustworthy)
  4 secret found in final zip (FAIL, zip left in place for inspection,
    DO NOT SHIP)
  5 whitelist matched nothing / zip empty
"""
import argparse
import fnmatch
import json
import os
import re
import sys
import zipfile

SENSITIVE_KEY = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|AUTH|CREDENTIAL|PRIVATE|BEARER|SESSION|COOKIE|APIKEY|API_KEY)", re.I)
GENERIC_PATTERNS = [
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github-pat", re.compile(r"ghp_[A-Za-z0-9]{30,}")),
    ("openai-style-key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("aws-access-key", re.compile(r"AKIA[A-Z0-9]{16}")),
    ("keyed-rpc-url", re.compile(r"https?://[^\s\"']*[?&](?:key|apikey|api_key|token)=[A-Za-z0-9_\-]{12,}", re.I)),
    ("ankr-keyed-rpc", re.compile(r"rpc\.ankr\.com/[^\s\"']+/[A-Za-z0-9_\-]{16,}")),
]


def load_secrets(args):
    """Return list of dicts: {label, value, source}. Values never printed."""
    secrets = []
    for path in args.secret_file or []:
        if not os.path.isfile(path):
            print("ERROR: secret file not found: %s" % path, file=sys.stderr)
            sys.exit(2)
        with open(path, encoding="utf-8", errors="replace") as f:
            for ln, line in enumerate(f, 1):
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if SENSITIVE_KEY.search(k) and len(v) >= 6:
                    secrets.append({"label": "%s:%s" % (os.path.basename(path), k.strip()),
                                    "value": v, "source": path})
    for path in args.secret_literal_file or []:
        if not os.path.isfile(path):
            print("ERROR: literal secret file not found: %s" % path, file=sys.stderr)
            sys.exit(2)
        with open(path, encoding="utf-8", errors="replace") as f:
            for ln, line in enumerate(f, 1):
                v = line.strip()
                if len(v) >= 6:
                    secrets.append({"label": "%s:line%d" % (os.path.basename(path), ln),
                                    "value": v, "source": path})
    for name in args.secret_env or []:
        v = os.environ.get(name)
        if v and len(v) >= 6:
            secrets.append({"label": "env:%s" % name, "value": v, "source": "env"})
    return secrets


def positive_control(secrets, control_files=None):
    """Positive control, two layers:
    1. Self-source: each extracted value must be findable (as bytes) inside
       its own source file - catches broken extraction (wrong field, bad
       stripping) that would make the scan a false negative.
    2. Cross-check: if --control-file(s) are given (e.g. the staging config
       the secrets supposedly came from), each value must appear in at least
       one of them; otherwise the value list itself is wrong -> untrustworthy.
    Returns list of labels that failed the control."""
    bad = []
    cache = {}

    def _read(path):
        if path not in cache:
            with open(path, "rb") as f:
                cache[path] = f.read()
        return cache[path]

    ctrl = []
    for cf in control_files or []:
        if not os.path.isfile(cf):
            print("ERROR: control file not found: %s" % cf, file=sys.stderr)
            sys.exit(2)
        ctrl.append(_read(cf))
    for s in secrets:
        if s["source"] != "env":
            if s["value"].encode() not in _read(s["source"]):
                bad.append(s["label"] + " (self-source)")
                continue
        if ctrl and not any(s["value"].encode() in blob for blob in ctrl):
            bad.append(s["label"] + " (control-file)")
    return bad


def scan_zip(zip_path, secrets, use_patterns):
    """Scan the final zip body itself. Returns (hits, member_count, total_bytes).
    Hit entries carry label/pattern + member name only, never the value."""
    hits = []
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        total = 0
        for name in names:
            try:
                data = z.read(name)
            except Exception as e:
                hits.append({"kind": "unreadable-member", "member": name, "detail": str(e)})
                continue
            total += len(data)
            for s in secrets:
                if s["value"].encode() in data:
                    hits.append({"kind": "secret-value", "label": s["label"], "member": name})
            if use_patterns:
                text = data.decode("utf-8", errors="ignore")
                for pname, pat in GENERIC_PATTERNS:
                    if pat.search(text):
                        hits.append({"kind": "pattern", "pattern": pname, "member": name})
    return hits, len(names), total


def cmd_scan(args):
    if not os.path.isfile(args.zip):
        print("ERROR: zip not found: %s" % args.zip, file=sys.stderr)
        return 2
    secrets = load_secrets(args)
    bad = positive_control(secrets, getattr(args, "control_file", None))
    if bad:
        print("FAIL positive control (scan untrustworthy) for: %s" % ", ".join(bad), file=sys.stderr)
        return 3
    hits, n, total = scan_zip(args.zip, secrets, args.patterns)
    print("scanned final zip: %s members=%d bytes=%d secrets_checked=%d patterns=%s" %
          (args.zip, n, total, len(secrets), bool(args.patterns)))
    if hits:
        for h in hits:
            print("HIT: %s" % json.dumps(h, ensure_ascii=False))
        print("RESULT: FAIL - secret material in final zip, DO NOT SHIP")
        return 4
    print("RESULT: PASS - no secret material in final zip")
    return 0


def cmd_pack(args):
    src = args.src
    if not os.path.isdir(src):
        print("ERROR: src dir not found: %s" % src, file=sys.stderr)
        return 2
    secrets = load_secrets(args)
    bad = positive_control(secrets, getattr(args, "control_file", None))
    if bad:
        print("FAIL positive control (scan untrustworthy) for: %s" % ", ".join(bad), file=sys.stderr)
        return 3
    matched = []
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
        for fn in files:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, src)
            if any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(fn, g) for g in args.allow):
                matched.append((full, rel))
    if not matched:
        print("FAIL: whitelist matched nothing", file=sys.stderr)
        return 5
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in sorted(matched, key=lambda x: x[1]):
            z.write(full, rel)
    # verify the artifact itself: list + scan
    with zipfile.ZipFile(args.out) as z:
        names = z.namelist()
    print("packed %d files -> %s" % (len(names), args.out))
    for n in names:
        print("  member: %s" % n)
    hits, n2, total = scan_zip(args.out, secrets, args.patterns)
    report = {"zip": args.out, "members": names, "secrets_checked": len(secrets),
              "patterns": bool(args.patterns), "hits": hits, "bytes_scanned": total}
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    if hits:
        for h in hits:
            print("HIT: %s" % json.dumps(h, ensure_ascii=False))
        print("RESULT: FAIL - secret material in final zip, DO NOT SHIP")
        return 4
    print("RESULT: PASS - packed by whitelist, final zip clean")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Whitelist zip packing + secret scan on the final zip body.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--secret-file", action="append", default=[])
        p.add_argument("--secret-literal-file", action="append", default=[])
        p.add_argument("--secret-env", action="append", default=[])
        p.add_argument("--patterns", action="store_true")
        p.add_argument("--control-file", action="append", default=[], help="file each secret value must appear in (cross-check positive control)")

    pp = sub.add_parser("pack", help="assemble zip by whitelist, then scan the final zip")
    pp.add_argument("--src", required=True)
    pp.add_argument("--out", required=True)
    pp.add_argument("--allow", action="append", required=True, help="whitelist glob, repeatable")
    pp.add_argument("--report", default=None)
    common(pp)
    pp.set_defaults(fn=cmd_pack)

    ps = sub.add_parser("scan", help="scan an existing zip body")
    ps.add_argument("--zip", required=True)
    common(ps)
    ps.set_defaults(fn=cmd_scan)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
