# verify 결과 — malro-sincheongseo (static)

- 판정: **PASS** · 0.48초

## 빌드

| 명령 | 코드 | 초 | 결과 |
|---|---|---|---|
| `python3 -m py_compile scripts/engine_py.py scripts/build_scenarios.py scripts/benchmark.py scripts/verify_doc_sync.py scripts/make_og.py scripts/check_http.py tests/test_engine.py tests/e2e_ui.py tests/ui_audit.py` | 0 | 0.037 | OK |

## 실행 · 준비

- 명령: `python3 -m http.server 8801 --bind 127.0.0.1` → http://127.0.0.1:8801/index.html
- 준비됨: True · 준비 시간 208 ms

## 확인

| 이름 | 코드 | 결과 | 근거 |
|---|---|---|---|
| index-200 | 0 | OK | ok |
| engine-js-200 | 0 | OK | ok |
| scenarios-24 | 0 | OK | ok |
| unit-tests | 0 | OK | ok |
| benchmark-gate | 0 | OK | ok |
| doc-sync | 0 | OK | ok |

## 수치 목표(budgets)

| 목표 | 한도 | 잰 값 | 판정 |
|---|---|---|---|
| ready_ms | 1500 | 208 | OK |

못 잰 목표(통과로 세지 않음): ci_p90_minutes
