#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_scenarios.py — 24개 가상 응답 시나리오(어르신 6명 × 말투 4종)를 만들고
엔진 왕복으로 정답을 확인한 뒤 data/scenarios.json 으로 쓴다.

    python3 scripts/build_scenarios.py

모든 인물·주소·번호·계좌는 가상 샘플이다(실제 인물·실제 신청 데이터 아님).
"""
# nextsast:ignore-file ULTRA-PII-KR-004 — 가상 시나리오 인물 6명의 허구 전화번호(실제 개인정보 아님)
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import engine_py as eng  # noqa: E402

DIGIT_READ = "영일이삼사오육칠팔구"


def ko_read(n: int) -> str:
    """정수 → 한글 수사 ('123' → '백이십삼', '1948' → '천구백사십팔', '540000' → '오십사만')."""
    if n == 0:
        return "영"
    units = ["", "십", "백", "천"]

    def read4(x: int) -> str:
        s = str(x)
        out = ""
        for i, ch in enumerate(s):
            d = int(ch)
            pos = len(s) - 1 - i
            if d == 0:
                continue
            if not (d == 1 and pos > 0):
                out += DIGIT_READ[d]
            out += units[pos]
        return out

    if n >= 10000:
        high, low = divmod(n, 10000)
        return read4(high) + "만" + (read4(low) if low else "")
    return read4(n)


def ko_digits(s: str) -> str:
    return "".join(DIGIT_READ[int(c)] if c.isdigit() else c for c in s)


def ko_groups(digits: str) -> str:
    """계좌·전화 숫자를 3자리씩(끝은 2~4자리) 끊어 한글로 읽는다."""
    return " ".join(ko_digits(g) for g in split_groups(digits))


def split_groups(digits: str):
    out = []
    i = 0
    while i < len(digits):
        rest = len(digits) - i
        if rest <= 4:
            out.append(digits[i:])
            break
        out.append(digits[i:i + 3])
        i += 3
    return out


def ko_address(addr: str) -> str:
    import re
    out = []
    for tok in addr.replace(",", " ").split():
        tok = re.sub(r"\d+", lambda m: ko_read(int(m.group(0))), tok)
        out.append(tok)
    return " ".join(out)


PERSONAS = [
    dict(key="김순자", age=78, y=1948, m=3, d=19,
         address="경기도 성남시 수정구 산성대로123번길 4, 101동 202호",
         phone="010-2547-1836", household="혼자 살아요", expected_household="본인 1인 가구",
         income=540000, bank_short="농협", bank="NH농협은행", account="352158274901",
         region="성남 수정구"),
    dict(key="박덕수", age=81, y=1945, m=10, d=2,
         address="경상남도 밀양시 밀양대로1784길 21, 305동 1104호",
         phone="010-4117-8256", household="부인이랑 둘이요", expected_household="배우자 포함 2인 가구",
         income=1120000, bank_short="국민은행", bank="KB국민은행", account="41250361784",
         region="밀양"),
    dict(key="이점례", age=76, y=1950, m=6, d=15,
         address="전라남도 담양군 담양읍 지침6길 8, 2층 201호",
         phone="010-7382-4905", household="딸이랑 같이 살아요", expected_household="자녀 포함 2인 가구",
         income=480000, bank_short="신한은행", bank="신한은행", account="110482759306",
         region="담양"),
    dict(key="최영식", age=83, y=1943, m=1, d=27,
         address="충청북도 충주시 중앙로 145, 3층",
         phone="010-5928-3147", household="아내하고 단둘이요", expected_household="배우자 포함 2인 가구",
         income=320000, bank_short="우체국", bank="우체국", account="20431768925",
         region="충주"),
    dict(key="한복순", age=79, y=1947, m=8, d=9,
         address="서울특별시 노원구 동일로227길 12, 405동 903호",
         phone="010-3651-7284", household="아들 내외랑 손자까지 넷이요", expected_household="자녀·손자녀 포함 4인 가구",
         income=2050000, bank_short="농협", bank="NH농협은행", account="302917546281",
         region="서울 노원구"),
    dict(key="윤정자", age=80, y=1946, m=11, d=30,
         address="부산광역시 해운대구 좌동순환로 68, 108동 1502호",
         phone="010-8743-6152", household="혼자 산다", expected_household="본인 1인 가구",
         income=0, bank_short="기업은행", bank="IBK기업은행", account="55308472196",
         region="부산 해운대구"),
]

STYLES = [
    ("A", "또박또박 · 숫자 그대로"),
    ("B", "한글 수사 · 또박또박"),
    ("C", "사투리 · 군말 섞임"),
    ("D", "더듬더듬 · 되묻기"),
]


def make_speech(p, style):
    name, y, m, d = p["key"], p["y"], p["m"], p["d"]
    digits_phone = p["phone"].replace("-", "")
    g1, g2, g3 = digits_phone[:3], digits_phone[3:7], digits_phone[7:]
    acc_groups = split_groups(p["account"])
    ko_phone_groups = f"{ko_digits(g1)} {ko_digits(g2)} {ko_digits(g3)}"
    ko_acc = " ".join(ko_digits(g) for g in acc_groups)
    ko_addr = ko_address(p["address"])
    if style == "A":
        income = f"한 달에 {p['income']:,}원 나와요" if p["income"] else "소득 없어요"
        return {
            "name_birth": f"{name}요, {y}년 {m}월 {d}일 생이에요",
            "address": p["address"],
            "phone": p["phone"],
            "household": p["household"],
            "income": income,
            "bank": f"{p['bank_short']} 통장이고 계좌는 {p['account']}이에요",
        }
    if style == "B":
        income = f"한 달에 {ko_read(p['income'])} 원 나와요" if p["income"] else "소득 없어요"
        return {
            "name_birth": f"{name}요, {ko_read(y)} 년 {ko_read(m)}월 {ko_read(d)}일 생이요",
            "address": ko_addr,
            "phone": f"{ko_phone_groups}이요",
            "household": p["household"],
            "income": income,
            "bank": f"{p['bank_short']} 통장이요 계좌는 {ko_acc}이요",
        }
    if style == "C":
        income = f"한 달에 {ko_read(p['income'])} 원 나온다 아이가" if p["income"] else "소득 없어요 아이가"
        return {
            "name_birth": f"아따 저는 {name}요, {ko_read(y)} 년 {ko_read(m)}월 {ko_read(d)}일 생이라예요",
            "address": f"아따 거기는 {ko_addr} 아이가",
            "phone": f"번호는 {ko_phone_groups} 라고 적었어요",
            "household": f"{p['household']} 아이가",
            "income": income,
            "bank": f"{p['bank_short']} 통장이고 계좌는 {ko_acc} 라고 써 놨어요",
        }
    # style D
    income = f"어… 한 달에… {ko_read(p['income'])} 원… 나와요" if p["income"] else "어… 소득 없어요"
    return {
        "name_birth": f"어… 저기, {name}요. {ko_read(y)} 년… {ko_read(m)}월 {ko_read(d)}일 생이에요",
        "address": f"어… {ko_addr}요.",
        "phone": f"어… {ko_digits(g1)}…{ko_digits(g2)}…{ko_digits(g3)}",
        "household": f"어… {p['household']}",
        "income": income,
        "bank": f"어… {p['bank_short']}… 통장이요, 계좌는… {'…'.join(ko_digits(g) for g in acc_groups)}요",
    }


def build():
    scenarios = []
    n = 0
    for p in PERSONAS:
        for code, label in STYLES:
            n += 1
            speech = make_speech(p, code)
            official = {
                "name": p["key"],
                "birth": f"{p['y']:04d}-{p['m']:02d}-{p['d']:02d}",
                "address": p["address"],
                "phone": p["phone"],
                "household": p["expected_household"],
                "income": f"{p['income']:,}원",
                "bank": f"{p['bank']} {p['account']}",
            }
            draft = eng.normalize(speech)
            attachments = {"bankbook": True, "income_proof": True, "signature": True}
            rejects = eng.precheck(draft, official, attachments)
            if rejects:
                raise AssertionError((p["key"], code, rejects, draft))
            if draft["name"] != official["name"]:
                raise AssertionError((p["key"], code, draft["name"]))
            if draft["birth"] != official["birth"]:
                raise AssertionError((p["key"], code, draft["birth"]))
            if draft["phone"] != official["phone"]:
                raise AssertionError((p["key"], code, draft["phone"]))
            if draft["household"] != official["household"]:
                raise AssertionError((p["key"], code, draft["household"]))
            if draft["income"] != official["income"]:
                raise AssertionError((p["key"], code, draft["income"]))
            if draft["bank"] != official["bank"]:
                raise AssertionError((p["key"], code, draft["bank"]))
            if eng.canon_address(draft["address"]) != eng.canon_address(official["address"]):
                raise AssertionError((p["key"], code, draft["address"]))
            base_rej = eng.baseline_precheck(eng.baseline_draft(speech), official)
            scenarios.append({
                "id": f"S{n:02d}",
                "persona": p["key"],
                "age": p["age"],
                "region": p["region"],
                "style_code": code,
                "style": label,
                "speech": speech,
                "official": official,
                "attachments": attachments,
                "expected": draft,
                "baseline_rejections": base_rej,
            })
    return scenarios


def main() -> int:
    scenarios = build()
    out = {
        "meta": {
            "title": "말로 쓰는 신청서 — 가상 응답 시나리오 24건",
            "note": "인물·주소·연락처·계좌·소득은 모두 가상 샘플이다. 실제 어르신·실제 신청 데이터가 아니다.",
            "today": "2026-12-29",
            "count": len(scenarios),
            "personas": len(PERSONAS),
            "styles": [{"code": c, "label": l} for c, l in STYLES],
        },
        "scenarios": scenarios,
    }
    path = ROOT / "data" / "scenarios.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {path} — {len(scenarios)} scenarios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
