# SECURITY — 말로 쓰는 신청서 (malro-sincheongseo 위협 모델)

## 자산 (asset / 보호 대상)

- 어르신이 말한 신청 정보(성명·생년월일·주소·연락처·가구원·소득·계좌) — 모두 가상 시나리오지만, 실제 사용 시에는 민감 개인정보가 된다.
- 화면에 보여 주는 초안·점검표의 무결성(빈칸을 통과로 표시하지 않는 것).
- 저장소 자체(공개돼도 비밀·실제 개인정보가 없어야 함).

## 행위자 (actor / 위협 주체)

- 입력 칸에 스크립트·HTML을 넣어 화면을 바꾸려는 악의적 입력.
- 가상 시나리오에 실제 사람의 개인정보를 섞어 올리려는 실수.
- 저장소·CI에 비밀 키를 커밋하려는 실수(자동화 계정·토큰).

## 신뢰 경계 (trust boundary)

- 브라우저 안(정적 HTML/CSS/JS + `data/scenarios.json`)이 유일한 실행 경계다. 서버·외부 API·분석 도구·쿠키 호출이 없다.
- 입력값은 `textContent`로만 DOM에 넣는다(`innerHTML` 사용 0). 정규식은 고정패턴·길이 제한 문자열에만 쓴다.
- `data/scenarios.json`·`reports/benchmark.json`은 저장소가 정한 정적 자산이고, 브라우저는 같은 출처의 fetch만 한다.

## 위협 (STRIDE)

- **Spoofing**: 없음 — 로그인·계정이 없다.
- **Tampering**: 입력값을 HTML로 해석하지 않는다. 초안 표·점검 목록 모두 `textContent`로 만든다.
- **Repudiation**: 판정 기록을 서버에 남기지 않는다(설계상 저장 없음). 초안은 A4 인쇄로 사용자가 보관한다.
- **Information disclosure**: 입력 내용을 네트워크로 보내지 않는다. 저장소에는 가상 값만 있다(실제 번호·계좌 0건).
- **Denial of service**: 입력 길이를 제한하지 않는 대신 정규식이 단순해 긴 입력에도 선형 시간이다. 화면이 느려지면 새로고침으로 복구된다.
- **Elevation of privilege**: 없음 — 권한·계정 개념이 없다.

## 비밀 (secret / 키 관리)

- API 키·토큰·비밀번호·인증서를 전혀 쓰지 않는다(외부 호출 0). CI는 `GITHUB_TOKEN`만 gitleaks에 넘기고, gitleaks가 저장소 이력을 스캔한다.
- 가상 시나리오의 연락처·계좌는 지어낸 값이며 실제 인물·실제 계좌와 겹치지 않게 만들었다(`tests/test_engine.py`의 가상성 검사).

## 신고 (report)

- 보안 문제를 찾으면 GitHub 저장소 `changgi/malro-sincheongseo`의 Issues에 제목 「[security]」로 알려 주세요. 공개가 곤란한 내용은 저장소 소유자(송창기)에게 GitHub을 통해 비공개로 전달해 주세요.
- 이 저장소는 정적 데모이며 실제 개인정보를 받지 않는다. 실제 어르신의 정보를 이슈에 적지 마세요.
