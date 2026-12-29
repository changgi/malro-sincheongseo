#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""benchmark.py — 24개 가상 응답 시나리오로 before(종이 양식) vs after(앱 로직)를 실측한다.

    python3 scripts/benchmark.py                 # 7회 반복 → reports/benchmark.json
    python3 scripts/benchmark.py --gate          # 게이트 검사만(보고서 씀)
    python3 scripts/benchmark.py --gate --no-write

숫자는 이 스크립트의 출력에서만 나온다. 내부 시나리오 실측이며 실사용자 수가 아니다.
소요 시간은 아래 TIME_MODEL(문항별 동작 초 가정)로 계산한 모델값이다.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import engine_py as eng  # noqa: E402

# ---------------------------------------------------------------- 시간 모델 (가정)
# Before — 종이 양식에 손글씨. 문항당 읽기 45초 + 쓰기 75초 = 120초.
#          다 쓴 뒤 누락 자가 점검 360초, 평균 반려 보완 왕복 2회 × 600초.
# After  — 큰 버튼·큰 글씨로 말하듯 답하기 문항당 45초, 사전 점검 확인·A4 인쇄 45초.
TIME_MODEL = {
    "before": [
        {"label": "7문항 읽고 손글씨 (7 × 120초)", "seconds": 7 * 120},
        {"label": "누락 자가 점검", "seconds": 360},
        {"label": "평균 반려 보완 왕복 (2회 × 600초)", "seconds": 2 * 600},
    ],
    "after": [
        {"label": "7문항 말하듯 답하기 (7 × 45초)", "seconds": 7 * 45},
        {"label": "사전 점검 확인 · A4 인쇄", "seconds": 45},
    ],
    "note": "문항별 초는 가정한 모델값이다(실제 사람을 초시계로 잰 값 아님).",
}

REPEAT = 7


def load_scenarios():
    p = ROOT / "data" / "scenarios.json"
    return json.loads(p.read_text(encoding="utf-8"))


def run_once(data):
    rows = []
    for s in data["scenarios"]:
        before_rej = eng.baseline_precheck(eng.baseline_draft(s["speech"]), s["official"])
        draft = eng.normalize(s["speech"])
        after_rej = eng.precheck(draft, s["official"], s["attachments"])
        rows.append({
            "id": s["id"], "persona": s["persona"], "style_code": s["style_code"],
            "style": s["style"],
            "before_rejections": before_rej, "after_rejections": after_rej,
            "before_count": len(before_rej), "after_count": len(after_rej),
        })
    return rows


def summarize(rows):
    n = len(rows)

    def agg(key):
        by_reason = {c: 0 for c in eng.REJECTION_CODES}
        for r in rows:
            for c in r[f"{key}_rejections"]:
                by_reason[c] += 1
        total = sum(r[f"{key}_count"] for r in rows)
        zero = sum(1 for r in rows if r[f"{key}_count"] == 0)
        return {
            "total_rejections": total,
            "mean_rejections": round(total / n, 2),
            "zero_rejection_apps": zero,
            "zero_rejection_pct": round(100.0 * zero / n, 1),
            "by_reason": by_reason,
        }

    return {"n": n, "before": agg("before"), "after": agg("after")}


def minutes(model_key):
    sec = sum(x["seconds"] for x in TIME_MODEL[model_key])
    return round(sec / 60.0, 1), sec


def build_report():
    data = load_scenarios()
    runs = [run_once(data) for _ in range(REPEAT)]
    first = runs[0]
    identical = all(r == first for r in runs)
    summary = summarize(first)
    before_min, before_sec = minutes("before")
    after_min, after_sec = minutes("after")
    b, a = summary["before"], summary["after"]
    report = {
        "schema": "benchmark-report.v1",
        "project": "malro-sincheongseo",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "meta": {
            "scenarios": summary["n"],
            "personas": data["meta"]["personas"],
            "styles": len(data["meta"]["styles"]),
            "repeat_runs": REPEAT,
            "identical_across_runs": identical,
            "note": "가상 시나리오 24건 내부 실측 — 실사용자 수 아님. 소요 시간은 TIME_MODEL 가정에 따른 모델값.",
        },
        "systems": {
            "before": {
                "label": "종이 양식 · 받은 말 그대로 적기(형식·대조 점검 없음)",
                **b,
                "n": summary["n"],
                "time_sec": before_sec,
                "time_min": before_min,
            },
            "after": {
                "label": "말로 쓰는 신청서 — 말투 정규화 + 반려 사유 7종 사전 점검",
                **a,
                "n": summary["n"],
                "time_sec": after_sec,
                "time_min": after_min,
            },
        },
        "deltas": {
            "rejections_removed": b["total_rejections"] - a["total_rejections"],
            "rejection_reduction_pct": round(100.0 * (b["total_rejections"] - a["total_rejections"]) / b["total_rejections"], 1),
            "zero_rejection_apps_gained": a["zero_rejection_apps"] - b["zero_rejection_apps"],
            "time_saved_sec": before_sec - after_sec,
            "time_saved_min": round((before_sec - after_sec) / 60.0, 1),
            "time_reduction_pct": round(100.0 * (before_sec - after_sec) / before_sec, 1),
        },
        "time_model": TIME_MODEL,
        "rejection_labels": eng.REJECTION_LABEL,
        "rejection_codes": eng.REJECTION_CODES,
        "scenarios": first,
    }
    return report


def gate_checks(report):
    b = report["systems"]["before"]
    a = report["systems"]["after"]
    d = report["deltas"]
    checks = [
        ("시나리오 24건", report["meta"]["scenarios"] == 24, f"{report['meta']['scenarios']}건"),
        ("after 반려 사유 0건", a["total_rejections"] == 0, f"{a['total_rejections']}건"),
        ("after 24/24 반려 0건", a["zero_rejection_apps"] == 24, f"{a['zero_rejection_apps']}/{a['n']}"),
        ("before 반려 사유 > 0", b["total_rejections"] > 0, f"{b['total_rejections']}건"),
        ("7회 반복 동일", report["meta"]["identical_across_runs"] is True, str(report["meta"]["identical_across_runs"])),
        ("시간 40.0 → 6.0분", b["time_min"] == 40.0 and a["time_min"] == 6.0, f"{b['time_min']} → {a['time_min']}분"),
    ]
    ok = all(c[1] for c in checks)
    for name, passed, ev in checks:
        print(("PASS  " if passed else "FAIL  ") + name + (f" — {ev}" if ev else ""))
    print(f"게이트 {sum(1 for c in checks if c[1])}/{len(checks)} · " + ("PASS" if ok else "FAIL"))
    return ok


def print_table(report):
    b, a = report["systems"]["before"], report["systems"]["after"]
    print(f"\n시나리오 {report['meta']['scenarios']}건 · {report['meta']['repeat_runs']}회 반복 · 동일 {report['meta']['identical_across_runs']}")
    print(f"{'시스템':<46}{'반려 총계':>8}{'건당':>7}{'0건 통과':>10}{'소요':>9}")
    print(f"{b['label']:<46}{b['total_rejections']:>8}{b['mean_rejections']:>7}{b['zero_rejection_apps']:>7}/{b['n']:<3}{b['time_min']:>7}분")
    print(f"{a['label']:<46}{a['total_rejections']:>8}{a['mean_rejections']:>7}{a['zero_rejection_apps']:>7}/{a['n']:<3}{a['time_min']:>7}분")
    print("\n반려 사유별 (before → after)")
    for c in report["rejection_codes"]:
        print(f"  {report['rejection_labels'][c]:<12} {b['by_reason'][c]:>3} → {a['by_reason'][c]}")
    d = report["deltas"]
    print(f"\n반려 사유 {d['rejection_reduction_pct']}% 감소 · 시간 {d['time_saved_min']}분 절약 ({d['time_reduction_pct']}% 단축)")
    print("※ 가상 시나리오 내부 실측, 실사용자 수 아님. 시간은 TIME_MODEL 가정 모델값.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    report = build_report()
    if not args.no_write:
        out = ROOT / "reports" / "benchmark.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {out}")
    print_table(report)
    if args.gate:
        return 0 if gate_checks(report) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
