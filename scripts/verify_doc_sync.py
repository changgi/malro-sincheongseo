#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_doc_sync.py — reports/benchmark.json 의 숫자와 문서(README·BENCHMARK_REPORT·EVIDENCE·index.html)를 대조한다.

    python3 scripts/verify_doc_sync.py --gate     # 어긋나면 종료코드 1, 맞으면 "어긋남 0"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", action="store_true")
    args = ap.parse_args()

    report = json.loads((ROOT / "reports" / "benchmark.json").read_text(encoding="utf-8"))
    b = report["systems"]["before"]
    a = report["systems"]["after"]
    d = report["deltas"]
    labels = report["rejection_labels"]
    codes = report["rejection_codes"]

    core = [
        f"{b['total_rejections']}건", f"{a['total_rejections']}건", f"{b['mean_rejections']}",
        f"{a['mean_rejections']}", f"{b['zero_rejection_apps']}/{b['n']}", f"{a['zero_rejection_apps']}/{a['n']}",
        f"{b['time_min']}분", f"{a['time_min']}분", f"{d['time_saved_min']}분",
        f"{d['time_reduction_pct']}%", f"{d['rejection_reduction_pct']}%",
    ]

    problems = []
    for name in ("README.md", "BENCHMARK_REPORT.md", "EVIDENCE.md", "index.html"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for tok in core:
            if tok not in text:
                problems.append(f"{name}: '{tok}' 없음")
        for c in codes:
            lab = labels[c]
            if lab not in text:
                problems.append(f"{name}: '{lab}' 없음")
            if name == "BENCHMARK_REPORT.md":
                row = f"| {lab} | {b['by_reason'][c]} | {a['by_reason'][c]} |"
                if row not in text:
                    problems.append(f"{name}: '{row}' 없음")
            if name == "README.md":
                frag = f"{lab} {b['by_reason'][c]} → {a['by_reason'][c]}"
                if frag not in text:
                    problems.append(f"{name}: '{frag}' 없음")

    for p in problems:
        print("FAIL " + p)
    print(f"어긋남 {len(problems)}")
    if args.gate:
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
