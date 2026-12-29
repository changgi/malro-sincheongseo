# 증빙 — 말로 쓰는 신청서 (malro-sincheongseo)

2026-12-29 · 저장소 `changgi/malro-sincheongseo` · 라이브 https://changgi.github.io/malro-sincheongseo/

## 1. 무엇을 확인했나 (요약)

| 항목 | 명령 | 결과 |
| --- | --- | --- |
| 시나리오 24건 생성·정답 확인 | `python3 scripts/build_scenarios.py` | 24건 · 엔진 왕복 반려 사유 0건 |
| 단위 시험 | `python3 -m unittest discover -s tests -p "test_*.py"` | 15개 통과 |
| 실측 게이트 | `python3 scripts/benchmark.py --gate --no-write` | 게이트 6/6 PASS · 156건 → 0건 · 40.0분 → 6.0분 |
| 문서 숫자 대조 | `python3 scripts/verify_doc_sync.py --gate` | 어긋남 0 |
| 화면 E2E (Chromium) | `python3 tests/e2e_ui.py --base http://127.0.0.1:8801 --shots docs/screenshots` | 23/23 통과 (JS↔Python 24건 일치 포함) |
| 화면 품질 점검 | `python3 tests/ui_audit.py --base http://127.0.0.1:8801 --out docs/ui-craft-local.json` | 27/27 · 100.0점 A+ |
| 저장소 표준 lint | `repo_standard.py lint --project . --json .verify/lint.json --md .verify/lint.md` | RS-1~RS-10 100.0 |
| verify 레시피 실행 | `repo_standard.py run --project . --out .verify` | PASS |
| 라이브 | `curl -s -o /dev/null -w "%{http_code}" https://changgi.github.io/malro-sincheongseo/` | 200 |
| GitHub Actions CI | `.github/workflows/ci.yml` (push main) | **success** (run 52474070691) |

## 2. 실측 숫자 (reports/benchmark.json)

- 시나리오 24건 = 가상 어르신 6명 × 말투 4종(A 숫자 그대로 · B 한글 수사 · C 사투리·군말 · D 더듬더듬), 7회 반복 모두 동일.
- Before(종이 양식 · 받은 말 그대로 적기): 반려 사유 156건 · 건당 6.5 · 반려 0건 통과 0/24 · 40.0분.
- After(말로 쓰는 신청서): 반려 사유 0건 · 건당 0.0 · 반려 0건 통과 24/24 · 6.0분.
- 반려 사유별 before → after:
  - 날짜 누락 24 → 0
  - 주소 불일치 18 → 0
  - 통장 사본 없음 24 → 0
  - 서명 없음 24 → 0
  - 소득 증빙 없음 24 → 0
  - 가족관계 미기재 24 → 0
  - 연락처 형식 오류 18 → 0
- 반려 사유 100.0% 감소 · 시간 34.0분 절약(85.0% 단축).
- 소요 시간은 `TIME_MODEL` 가정에 따른 모델값(실측 타이머 아님), 수치는 내부 시나리오 실측(실사용자 수 아님).

## 3. 화면 시험 (tests/e2e_ui.py · 23/23)

- h1 하나 · 시나리오 24개 목록 · 제목 일치.
- JS 엔진(`src/engine.js`)과 Python 엔진(`scripts/engine_py.py`)이 24건 모두 같은 초안·같은 판정.
- S01(숫자 그대로) → 초안 만들기 → "반려 사유 0건 · 빠진 칸 0곳", 점검 7개 통과.
- '통장 사본 챙겼어요' 스위치를 끔 → "반려 사유 1건", 실패 사유 '통장 사본 없음'.
- 주소 칸을 비움 → 초안 표에 빨간 칸(.missing), 배너에 "빠진 칸".
- S02(한글 수사)·S24(더듬더듬, IBK기업은행)도 0건.
- A4 인쇄 단추 활성 · `@media print` 규칙 존재.
- 390px · 375px 가로 넘침 0 · 터치 대상 44px 이상 0건 위반 · 문항 글씨 21.44px · 페이지 오류 0 · 콘솔 오류 0.
- 결과: `docs/screenshots/e2e-results.json`, 사진 6장(`docs/screenshots/01~06-*.png`).

## 4. 화면 품질 (tests/ui_audit.py · 27/27 · 100.0 A+)

- 단일 h1 · footer · lang=ko · viewport · theme-color · OG 이미지 · twitter:card · favicon · skip link · img alt 0건.
- prefers-reduced-motion · :focus-visible · transition:all 없음 · touch-action: manipulation · @media print.
- 대비 최저 6.95:1 (AA 4.5:1 이상, 4.5:1 미만 0개).
- 본문 18px · 문항 글씨 21.44px · 입력칸 20.48px · 단추 20px.
- 390px · 375px · 320px 가로 넘침 0.
- 결과: `docs/ui-craft-local.json`.

## 5. 산출물

- `reports/benchmark.json` — 실측 원본
- `docs/screenshots/og-cover.png` — 공유 카드 1200×630
- `docs/screenshots/01-desktop-hero.png` · `02-desktop-draft.png` · `03-desktop-missing-bankbook.png` · `04-desktop-missing-address.png` · `05-mobile-390-top.png` · `06-mobile-390-draft.png`
- `docs/ui-craft-local.json` · `docs/screenshots/e2e-results.json`
- `.verify/lint.json` · `.verify/lint.md` · `.verify/verify-report.json` · `.verify/verify-report.md`
- 로컬 배포 zip: `deliverables/ai-bulssi-taesanji-20261229/malro-sincheongseo_20261229.zip`
