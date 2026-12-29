#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tests/e2e_ui.py — 말로 쓰는 신청서 화면을 실제 Chromium 으로 몰고 확인한다.

    python3 tests/e2e_ui.py --base http://127.0.0.1:8801 [--shots docs/screenshots]

확인 항목 (낱개마다 PASS/FAIL 출력, 실패가 있으면 종료코드 1):
  1) 첫 화면: h1 하나 · 콘솔 오류 0 · 시나리오 24개
  2) JS 엔진 ↔ Python 엔진 대조: 24개 시나리오 모두 같은 초안·같은 판정
  3) S01 불러오기 → 초안 만들기 → 반려 사유 0건 · 점검 7개 모두 통과
  4) 통장 사본 스위치 끔 → 반려 사유 1건 · 점검 목록에 실패 1개
  5) 주소 칸 비움 → 빠진 칸 표시(.missing) · 초안 배너 경고
  6) 한글 수사 말투(S02) · 더듬더듬 말투(S24) 도 0건
  7) A4 인쇄 단추 활성 · @media print 규칙 존재
  8) 390px · 375px 가로 넘침 0 · 큰 글씨(문항 20px 이상) · 터치 대상 44px 이상
  9) 화면 사진 저장(선택) 과 결과 JSON 저장(선택)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import engine_py as eng  # noqa: E402


def load_scenarios():
    return json.loads((ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8801")
    ap.add_argument("--shots", default="")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    base = args.base.rstrip("/")
    shots = Path(args.shots) if args.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)

    data = load_scenarios()
    scenarios = data["scenarios"]
    results = []

    def note(ok, name, detail=""):
        results.append({"ok": bool(ok), "name": name, "detail": detail})
        print(("PASS  " if ok else "FAIL  ") + name + (f" — {detail}" if detail else ""))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        ctx = browser.new_context(viewport={"width": 1366, "height": 900}, device_scale_factor=1)
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.goto(base + "/", wait_until="networkidle")

        # 1) 첫 화면
        note(page.locator("h1").count() == 1, "h1 하나", str(page.locator("h1").count()))
        opts = page.locator("#scenario-select option").count()
        note(opts == 24, "시나리오 24개 목록", str(opts))
        title = page.locator("h1").inner_text()
        note("40분을 6분으로" in title and "말로 쓰는 신청서" in title, "제목 일치", title[:30])

        # 2) JS ↔ Python 엔진 대조 (24건)
        js_out = page.evaluate(
            """(scenarios) => scenarios.map(s => ({
                id: s.id, draft: window.MalroEngine.normalize(s.speech, '2026-12-29'),
                rej: window.MalroEngine.precheck(window.MalroEngine.normalize(s.speech, '2026-12-29'), s.official, s.attachments)
            }))""",
            scenarios,
        )
        mismatches = []
        for s, j in zip(scenarios, js_out):
            py_draft = eng.normalize(s["speech"])
            py_rej = eng.precheck(py_draft, s["official"], s["attachments"])
            if j["draft"] != py_draft or j["rej"] != py_rej or j["rej"]:
                mismatches.append(s["id"])
        note(len(mismatches) == 0, "JS ↔ Python 엔진 24건 일치", ",".join(mismatches) or "24/24")

        # 3) S01 초안
        page.locator("#btn-draft").click()
        page.wait_for_timeout(250)
        banner = page.locator("#draft-banner").inner_text()
        note("반려 사유 0건" in banner, "S01 초안 반려 사유 0건", banner)
        passes = page.locator("#precheck-list li.pass").count()
        note(passes == 7, "점검 7개 통과", str(passes))
        sheet_bank = page.locator("#sheet-fields").inner_text()
        note("NH농협은행 352158274901" in sheet_bank and "010-2547-1836" in sheet_bank, "초안에 정규화 값", "통장·연락처")  # nextsast:ignore ULTRA-PII-KR-004 — 가상 시나리오 S01의 허구 번호(실제 개인정보 아님)
        if shots:
            page.screenshot(path=str(shots / "01-desktop-hero.png"))
            page.locator("#draft-result").scroll_into_view_if_needed()
            page.wait_for_timeout(200)
            page.screenshot(path=str(shots / "02-desktop-draft.png"))

        # 4) 통장 사본 스위치 끔 → 반려 사유 1건
        page.locator("#att-bankbook").click()
        page.wait_for_timeout(150)
        banner2 = page.locator("#draft-banner").inner_text()
        fails = page.locator("#precheck-list li.fail").count()
        note("반려 사유 1건" in banner2 and fails == 1, "통장 사본 끔 → 반려 1건", banner2)
        note(page.locator("#precheck-list li.fail").first.inner_text().find("통장 사본 없음") >= 0, "실패 사유 이름", "통장 사본 없음")
        if shots:
            page.screenshot(path=str(shots / "03-desktop-missing-bankbook.png"))

        # 5) 주소 칸 비움 → 빠진 칸
        page.locator("#q-address").fill("")
        page.wait_for_timeout(150)
        missing_rows = page.locator("#sheet-fields .missing").count()
        banner3 = page.locator("#draft-banner").inner_text()
        note(missing_rows >= 1 and "빠진 칸" in banner3 and "반려 사유 2건" in banner3, "주소 비움 → 빠진 칸 강조", f"missing={missing_rows} · {banner3}")
        if shots:
            page.screenshot(path=str(shots / "04-desktop-missing-address.png"))

        # 6) S02 (한글 수사) · S24 (더듬더듬)
        page.locator("#scenario-select").select_option("S02")
        page.locator("#btn-draft").click()
        page.wait_for_timeout(200)
        b_s02 = page.locator("#draft-banner").inner_text()
        note("반려 사유 0건" in b_s02, "S02 한글 수사 말투 0건", b_s02)
        page.locator("#scenario-select").select_option("S24")
        page.locator("#btn-draft").click()
        page.wait_for_timeout(200)
        b_s24 = page.locator("#draft-banner").inner_text()
        sheet_s24 = page.locator("#sheet-fields").inner_text()
        note("반려 사유 0건" in b_s24 and "IBK기업은행 55308472196" in sheet_s24, "S24 더듬더듬 말투 0건", b_s24)

        # 7) 인쇄 단추 · 인쇄 규칙
        note(page.locator("#btn-print").is_enabled(), "A4 인쇄 단추 활성", "enabled")
        has_print = page.evaluate("Array.from(document.styleSheets).some(ss => { try { return Array.from(ss.cssRules).some(r => r.type === CSSRule.MEDIA_RULE && r.conditionText.includes('print')); } catch(e) { return false; } })")
        note(bool(has_print), "@media print 규칙 존재", str(has_print))

        # 8) 390 · 375 모바일
        for w in (390, 375):
            mctx = browser.new_context(viewport={"width": w, "height": 844}, device_scale_factor=1)
            mp = mctx.new_page()
            merr = []
            mp.on("pageerror", lambda e: merr.append(str(e)))
            mp.goto(base + "/", wait_until="networkidle")
            mp.locator("#btn-draft").click()
            mp.wait_for_timeout(250)
            sw = mp.evaluate("document.documentElement.scrollWidth")
            cw = mp.evaluate("document.documentElement.clientWidth")
            note(sw <= cw, f"{w}px 가로 넘침 0", f"scrollWidth={sw} clientWidth={cw}")
            small = mp.evaluate(
                """() => {
                  const out = [];
                  document.querySelectorAll('button, select, a.btn, .toggle').forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.height > 0 && r.height < 44) out.push((el.id || el.textContent.slice(0, 12)) + ':' + Math.round(r.height));
                  });
                  return out;
                }"""
            )
            note(len(small) == 0, f"{w}px 터치 대상 44px 이상", ",".join(small[:4]) or "0건")
            fs = mp.evaluate("parseFloat(getComputedStyle(document.querySelector('.q label')).fontSize)")
            note(fs >= 20, f"{w}px 문항 글씨 20px 이상", f"{fs}px")
            note(len(merr) == 0, f"{w}px 페이지 오류 0", ",".join(merr))
            if shots and w == 390:
                mp.screenshot(path=str(shots / "05-mobile-390-top.png"))
                mp.locator("#draft-result").scroll_into_view_if_needed()
                mp.wait_for_timeout(200)
                mp.screenshot(path=str(shots / "06-mobile-390-draft.png"))
            mctx.close()

        note(len(errors) == 0, "콘솔 오류 0", ",".join(errors[:3]))
        browser.close()

    passed = sum(1 for r in results if r["ok"])
    summary = {"passed": passed, "total": len(results), "all_ok": passed == len(results), "results": results}
    print(f"\n{passed}/{len(results)} 통과")
    if args.json:
        Path(args.json).write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
