# DESIGN — 말로 쓰는 신청서

## 색 (color / palette)

- 종이: `--paper #fbf7ef`, `--paper-2 #f2ead9`, 카드 `--card #fffdf8` — 복지관 안내문 같은 따뜻한 종이 톤.
- 먹: `--ink #1c2622`, 보조 `--ink-soft #44514b`.
- 소나무(주): `--pine #1f3a32`, `--pine-2 #2c5347` — 제목·단추·표 머리.
- 감(강조): `--persimmon #b4532a`, `--persimmon-ink #87391a` — 사람 이야기·링크.
- 상태: 통과 `--good #1c6a43` / `--good-bg #e7f2ea`, 반려 `--bad #a3271b` / `--bad-bg #fbeae7`.
- 대비: 본문·보조글·표·배지 모두 WCAG AA 4.5:1 이상(실측 최저 6.95:1).

## 글꼴 (typography)

- 제목: `--serif` (Noto Serif KR · Noto Serif CJK KR · Nanum Myeongjo · Batang) — 신청서·안내문의 활자 느낌.
- 본문·입력·단추: `--sans` (Apple SD Gothic Neo · Malgun Gothic · Noto Sans KR) — 시스템 글꼴만, 외부 글꼴 호출 0.
- 크기: 본문 18px, 문항 제목 1.34rem(21.44px), 입력칸 1.28rem(20.48px), 안내 0.92rem, h1 clamp(1.75rem, 4.6vw, 3rem).
- 숫자: 표는 `font-variant-numeric: tabular-nums`.

## 간격 (spacing / layout)

- 본문 최대 폭 1120px, 쪽 여백 20px. 섹션 위 여백 44px.
- 문항 카드 그리드: 1열(모바일) → 2열(860px 이상), 7번 문항은 가로 전체(`grid-column: 1 / -1`).
- 결과 영역: 1열 → 960px 이상에서 초안(A4 비율) 1.45fr + 점검 목록 1fr.
- 반지름 12~16px, 카드 테두리 1px `--line`, 초점 테두리 3px `--focus`.

## 컴포넌트 (components)

- `.btn`(최소 높이 48px) · `.btn-big`(60px, 1.25rem) · `.btn-primary/secondary/ghost`.
- `.q` 문항 카드: 번호 원(`.q-num`), 질문(`label`), 도움말(`.q-help`), 입력(`textarea`/`input`), 정리 결과 미리보기(`.q-preview`).
- `.toggle` — `role="switch"` 큰 스위치(56px), `aria-checked`로 상태 표현.
- `.sheet` — A4 인쇄용 신청서 초안, `.missing` 빨간 칸 + `.badge-missing`.
- `.precheck-list` — 반려 사유 7종, `.pass` / `.fail` + 힌트.
- 표(`table`) — 실측표, 좁은 화면에서는 `.table-wrap` 안에서 가로 스크롤.

## 접근성 (accessibility)

- `lang="ko"`, 단일 h1, 건너뛰기 링크(`.skip-link`), `:focus-visible` 3px 외곽선.
- 44px 이상 터치 대상, `touch-action: manipulation`, `prefers-reduced-motion`에서 움직임 끔.
- 대비 4.5:1 이상(최저 6.95:1), 색만으로 뜻을 전하지 않음(✓/✕ 글자 + 이름 + 힌트).
- 390px·375px·320px 가로 넘침 0.
- `@media print` — A4 한 장에 초안만 인쇄(`@page { size: A4; margin: 14mm }`).
