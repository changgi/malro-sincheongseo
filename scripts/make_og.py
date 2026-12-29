#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_og.py — 공유 카드(OG 이미지 1200×630)를 Chromium 으로 그려 docs/screenshots/og-cover.png 로 저장한다.

    LD_LIBRARY_PATH=<chromium libs> python3 scripts/make_og.py
"""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots" / "og-cover.png"

HTML = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { width: 1200px; height: 630px; background: #fbf7ef; color: #1c2622;
  font-family: "Noto Sans CJK KR", "Noto Sans KR", sans-serif; padding: 52px 64px 44px;
  display: flex; flex-direction: column; justify-content: space-between;
  border-left: 22px solid #b4532a; }
.eyebrow { display: inline-block; background: #1f3a32; color: #f7f1e3; font-weight: 800; font-size: 24px;
  padding: 8px 18px; border-radius: 999px; letter-spacing: .02em; width: fit-content; }
h1 { font-family: "Noto Serif CJK KR", "Noto Serif KR", serif; font-size: 56px; line-height: 1.24; letter-spacing: -.02em; margin-top: 26px; }
h1 em { font-style: normal; color: #b4532a; }
.sub { font-size: 30px; font-weight: 700; color: #2c5347; margin-top: 18px; }
.nums { display: flex; gap: 16px; margin-top: 22px; }
.num { background: #fffdf8; border: 2px solid #d6cab4; border-radius: 16px; padding: 12px 20px; }
.num b { display: block; font-family: "Noto Serif CJK KR", serif; font-size: 38px; color: #1f3a32; }
.num span { font-size: 21px; color: #44514b; font-weight: 700; }
.foot { display: flex; justify-content: space-between; font-size: 22px; color: #44514b; font-weight: 700; }
</style></head><body>
<div>
  <div class="eyebrow">AI 불씨 타산지석 1호 · 복지 신청서 도우미</div>
  <h1>세 번 반려되던 어르신 신청서,<br><em>40분을 6분으로</em> — 말로 쓰는 신청서</h1>
  <p class="sub">김순자 할머니(78세)가 말하듯 답하면, 반려 사유 7종을 접수 전에 잡습니다.</p>
  <div class="nums">
    <div class="num"><b>40분 → 6분</b><span>작성 시간</span></div>
    <div class="num"><b>156건 → 0건</b><span>반려 사유 (24건 시나리오)</span></div>
    <div class="num"><b>24/24</b><span>반려 0건 통과</span></div>
  </div>
</div>
<div class="foot"><span>changgi.github.io/malro-sincheongseo</span><span>가상 시나리오 내부 실측 · 실사용자 수 아님</span></div>
</body></html>"""


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        pg.set_content(HTML, wait_until="load")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
        b.close()
    print("wrote", OUT, OUT.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
