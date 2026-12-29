# -*- coding: utf-8 -*-
"""말로 쓰는 신청서 — 규칙 엔진 (Python).

브라우저의 src/engine.js 와 같은 규칙을 같은 순서로 구현한 대조 구현이다.
tests/test_engine.py 와 tests/e2e_ui.py 가 두 구현의 출력이 24개 시나리오에서
모두 같은지 대조한다.
"""
from __future__ import annotations

import re

DIGIT = {
    "영": 0, "공": 0, "일": 1, "이": 2, "삼": 3, "사": 4, "오": 5,
    "육": 6, "륙": 6, "칠": 7, "팔": 8, "구": 9,
}
UNIT = {"십": 10, "백": 100, "천": 1000}
NATIVE_TENS = {"열": 10, "스물": 20, "스무": 20, "서른": 30, "마흔": 40, "쉰": 50,
               "예순": 60, "일흔": 70, "여든": 80, "아흔": 90}
NATIVE_ONES = {"하나": 1, "한": 1, "둘": 2, "두": 2, "셋": 3, "세": 3, "넷": 4, "네": 4,
               "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9}
NATIVE_DAYS = {"하루": 1, "이틀": 2, "사흘": 3, "나흘": 4, "닷새": 5, "엿새": 6,
               "이레": 7, "여드레": 8, "아흐레": 9, "열흘": 10}
MONTH_SPECIAL = {"시월": 10, "십월": 10, "유월": 6, "육월": 6, "정월": 1}

NAME_STOP = {"어", "음", "저기", "저는", "제", "제가", "이름은", "성함은", "아따",
             "뭐라카노", "그", "자", "여보세요", "안녕하세요", "저", "나", "제이름은"}
NAME_SUFFIXES = ["이라고요", "이라고", "입니다", "이에요", "예요", "이라예요", "이오",
                 "이요", "라고요", "라고", "요"]

ADDR_SUFFIXES = ["이라고요", "아이가", "이라예요", "이에요", "입니다", "이요", "이오", "요"]

BANKS = [
    ("NH농협은행", ["농협", "축협", "NH"]),
    ("KB국민은행", ["국민", "KB"]),
    ("신한은행", ["신한"]),
    ("우체국", ["우체국", "우정"]),
    ("IBK기업은행", ["기업", "IBK"]),
    ("하나은행", ["하나"]),
    ("Sh수협은행", ["수협"]),
    ("카카오뱅크", ["카카오", "카뱅"]),
    ("토스뱅크", ["토스"]),
]

REL_GROUPS = [
    ("배우자", ["남편", "영감", "아내", "마누라", "부인", "와이프", "배우자"]),
    ("자녀", ["아들", "딸", "자녀", "며느리", "사위", "애들"]),
    ("손자녀", ["손자", "손녀"]),
    ("부모", ["어머니", "아버지", "엄마", "아빠", "모친", "부친", "부모"]),
]
COUNT_WORDS = {"하나": 1, "한": 1, "1": 1, "둘": 2, "두": 2, "2": 2, "셋": 3, "세": 3, "3": 3,
               "넷": 4, "네": 4, "4": 4, "다섯": 5, "5": 5, "여섯": 6, "6": 6}

# 반려 사유 7종 (접수 창구가 되돌려 보내는 사유)
REJECTION_CODES = [
    "date_missing", "address_mismatch", "bankbook_missing", "signature_missing",
    "income_proof_missing", "household_missing", "phone_invalid",
]
REJECTION_LABEL = {
    "date_missing": "날짜 누락",
    "address_mismatch": "주소 불일치",
    "bankbook_missing": "통장 사본 없음",
    "signature_missing": "서명 없음",
    "income_proof_missing": "소득 증빙 없음",
    "household_missing": "가족관계 미기재",
    "phone_invalid": "연락처 형식 오류",
}


def ko_to_int(s):
    """한글 수사('천구백사십팔', '오십사만', '백이십삼') → 정수. 실패하면 None."""
    if s is None:
        return None
    s = s.strip()
    if not s:
        return None
    if re.fullmatch(r"\d+", s):
        return int(s)
    total = 0
    cur = 0
    if len(s) > 1 and s[0] in NATIVE_TENS and s[1:] in NATIVE_ONES:
        return NATIVE_TENS[s[0]] + NATIVE_ONES[s[1:]]
    for ch in s:
        if ch in NATIVE_TENS:
            total += NATIVE_TENS[ch]
        elif ch in DIGIT:
            cur = DIGIT[ch]
        elif ch in UNIT:
            total += (cur if cur else 1) * UNIT[ch]
            cur = 0
        elif ch == "만":
            total = (total + cur) * 10000
            cur = 0
        else:
            return None
    return total + cur


def _strip_suffix(tok, suffixes):
    changed = True
    while changed and len(tok) > 2:
        changed = False
        for suf in suffixes:
            if tok.endswith(suf) and len(tok) - len(suf) >= 2:
                tok = tok[: -len(suf)]
                changed = True
                break
    return tok


def norm_name(s):
    text = re.sub(r"[…\.\,\?\!~·]", " ", s or "")
    for tok in text.split():
        t = tok.strip()
        if not t or t in NAME_STOP:
            continue
        if not re.fullmatch(r"[가-힣]{2,6}", t):
            continue
        t = _strip_suffix(t, NAME_SUFFIXES)
        if 2 <= len(t) <= 4 and t not in NAME_STOP:
            return t
    return ""


def norm_birth(s):
    t = (s or "").replace("…", " ")
    y = None
    m = re.search(r"(\d{4})\s*년", t)
    if m:
        y = int(m.group(1))
    else:
        m = re.search(r"(\d{2})\s*년", t)
        if m:
            y = int(m.group(1)) + 1900
        else:
            m = re.search(r"([가-힣]{2,8})\s*년", t)
            if m:
                y = ko_to_int(m.group(1))
                if y is not None and y < 100:
                    y += 1900
    mo = None
    m = re.search(r"(시월|십월|유월|육월|정월)", t)
    if m:
        mo = MONTH_SPECIAL[m.group(1)]
    elif (m := re.search(r"(\d{1,2})\s*월", t)):
        mo = int(m.group(1))
    else:
        m = re.search(r"([가-힣]{1,3})\s*(?:월|달)", t)
        if m:
            w = m.group(1)
            if w in MONTH_SPECIAL:
                mo = MONTH_SPECIAL[w]
            elif w in NATIVE_TENS:
                mo = NATIVE_TENS[w]
            elif w in NATIVE_ONES:
                mo = NATIVE_ONES[w]
            else:
                mo = ko_to_int(w)
    d = None
    m = re.search(r"(\d{1,2})\s*(?:일|날)(?!월)", t)
    if m:
        d = int(m.group(1))
    else:
        m = re.search(r"([가-힣]{1,3})\s*(?:일|날)(?!월)", t)
        if m:
            w = m.group(1)
            if w in NATIVE_DAYS:
                d = NATIVE_DAYS[w]
            elif w in NATIVE_ONES:
                d = NATIVE_ONES[w]
            else:
                d = ko_to_int(w)
    if y is None or mo is None or d is None:
        return ""
    if not (1900 <= y <= 2015 and 1 <= mo <= 12 and 1 <= d <= 31):
        return ""
    return f"{y:04d}-{mo:02d}-{d:02d}"


def _digit_runs(s):
    """한글 숫자음/숫자 덩어리만 뽑는다. 조사('이요')의 '이'가 섞이지 않게 토큰 끝 조사를 먼저 뗀다."""
    runs = []
    for tok in re.split(r"\s+", (s or "").strip()):
        t = re.sub(r"[^0-9가-힣\-]", "", tok)
        if not t:
            continue
        for suf in ["이라고요", "이라예요", "이에요", "입니다", "이요", "이오", "요", "라고", "라예요", "예요"]:
            if t.endswith(suf) and len(t) > len(suf):
                t = t[: -len(suf)]
                break
        if t and all((c in DIGIT or c.isdigit() or c == "-") for c in t):
            runs.append(t)
    return runs


def norm_phone(s):
    runs = _digit_runs(s)
    digits = "".join(str(DIGIT.get(c, c)) for r in runs for c in r if c in DIGIT or c.isdigit())
    digits = re.sub(r"\D", "", digits)
    if len(digits) == 11 and digits.startswith("01"):
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    return ""


def norm_address(s):
    t = (s or "").replace("…", " ").replace("\n", " ")
    t = re.sub(r"[\,\.\?\!~·]", " ", t)
    toks = [x for x in t.split() if x]
    while toks:
        last = toks[-1]
        for suf in ADDR_SUFFIXES:
            if last.endswith(suf) and len(last) >= len(suf):
                last = last[: -len(suf)]
                break
        if last:
            toks[-1] = last
            break
        toks.pop()
    start = None
    for i, tok in enumerate(toks):
        if re.search(r"(특별시|광역시|도|시)$", tok):
            start = i
            break
    if start is None:
        start = 0
    toks = toks[start:]
    out = []
    for tok in toks:
        prev = out[-1] if out else ""
        tok = re.sub(
            r"([영공일이삼사오육륙칠팔구십백천]+)(번길|번지|동|호|가|층|길)",
            lambda m: f"{ko_to_int(m.group(1))}{m.group(2)}",
            tok,
        )
        # 도로명(…로·…길) 바로 뒤에 홀로 온 한글 수사는 건물번호다 ("중앙로 백사십오" → "중앙로 145")
        if re.fullmatch(r"[영공일이삼사오육륙칠팔구십백천]+", tok) and re.search(r"(로|길)$", prev):
            tok = str(ko_to_int(tok))
        out.append(tok)
    return " ".join(out)


def canon_address(s):
    t = re.sub(r"[\s\,\.·]", "", s or "")
    return t.replace("번지", "")


def norm_household(s):
    t = (s or "").strip()
    if not t:
        return ""
    if re.search(r"혼자|혹자|독거|나\s*하나|한\s*사람|혼밥|싱글", t):
        return "본인 1인 가구"
    rels = [name for name, kws in REL_GROUPS if any(k in t for k in kws)]
    n = None
    m = re.search(r"(하나|한|둘|두|셋|세|넷|네|다섯|여섯|[1-6])\s*(?:명|식구|사람|가구)", t)
    if m:
        n = COUNT_WORDS[m.group(1)]
    else:
        m = re.search(r"(둘이|단둘이|셋이|넷이)", t)
        if m:
            n = 2 if "둘" in m.group(1) else (3 if "셋" in m.group(1) else 4)
    if n is None:
        n = 1 + len(rels) if rels else None
    if n is None:
        return ""
    if n == 1:
        return "본인 1인 가구"
    if not rels:
        return f"본인 포함 {n}인 가구"
    return f"{'·'.join(rels)} 포함 {n}인 가구"


def norm_income(s):
    t = (s or "").replace(",", "")
    if re.search(r"소득[이가]?\s*없|없어|없어요|없습니다|(?<![0-9])0\s*원|영원|제로", t):
        return "0원"
    m = re.search(r"([0-9가-힣]+?)\s*원", t)
    if not m:
        return ""
    w = re.sub(r"[^0-9가-힣]", "", m.group(1))
    mm = re.search(r"[0-9영공일이삼사오육륙칠팔구십백천만]+$", w)
    if not mm:
        return ""
    n = ko_to_int(mm.group(0))
    if n is None:
        return ""
    return f"{n:,}원"


def norm_bank(s):
    t = s or ""
    bank = next((name for name, kws in BANKS if any(k in t for k in kws)), "")
    if not bank:
        return ""
    runs = _digit_runs(t)
    digits = "".join(str(DIGIT.get(c, c)) for r in runs for c in r if c in DIGIT or c.isdigit())
    digits = re.sub(r"\D", "", digits)
    if len(digits) < 9:
        return bank
    return f"{bank} {digits}"


def normalize(speech, today="2026-12-29"):
    """말한 내용 6칸 → 신청서 초안 8칸(신청일 자동)."""
    return {
        "name": norm_name(speech.get("name_birth", "")),
        "birth": norm_birth(speech.get("name_birth", "")),
        "address": norm_address(speech.get("address", "")),
        "phone": norm_phone(speech.get("phone", "")),
        "household": norm_household(speech.get("household", "")),
        "income": norm_income(speech.get("income", "")),
        "bank": norm_bank(speech.get("bank", "")),
        "apply_date": today,
    }


def precheck(draft, official, attachments):
    """반려 사유 7종 사전 점검. 반환값은 실패한 사유 코드 목록(빈 목록 = 반려 0건)."""
    codes = []
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", draft.get("apply_date", "") or ""):
        codes.append("date_missing")
    if not draft.get("address") or canon_address(draft["address"]) != canon_address(official.get("address", "")):
        codes.append("address_mismatch")
    if not attachments.get("bankbook"):
        codes.append("bankbook_missing")
    if not attachments.get("signature"):
        codes.append("signature_missing")
    if not attachments.get("income_proof"):
        codes.append("income_proof_missing")
    if not draft.get("household"):
        codes.append("household_missing")
    if not re.fullmatch(r"01[016789]-\d{3,4}-\d{4}", draft.get("phone", "") or ""):
        codes.append("phone_invalid")
    return codes


def baseline_draft(speech):
    """Before — 받은 말을 그대로 칸에 적고, 날짜·서명·첨부는 손으로 챙겨야 하는 종이 양식."""
    return {
        "name": speech.get("name_birth", ""),
        "birth": "",
        "address": speech.get("address", ""),
        "phone": speech.get("phone", ""),
        "household": speech.get("household", ""),
        "income": speech.get("income", ""),
        "bank": speech.get("bank", ""),
        "apply_date": "",
    }


def baseline_precheck(draft, official):
    """Before 점검 — 칸이 비었는지만 본다(형식·대조 없음). 날짜·서명·첨부는 칸이 없어 늘 빠짐."""
    codes = []
    if not draft.get("apply_date"):
        codes.append("date_missing")
    if not draft.get("address"):
        codes.append("address_mismatch")
    elif canon_address(draft["address"]) != canon_address(official.get("address", "")):
        codes.append("address_mismatch")
    codes.append("bankbook_missing")
    codes.append("signature_missing")
    codes.append("income_proof_missing")
    # 종이 양식의 '가구원 관계' 칸에 "혼자 살아요" 같은 말이 그대로 적히면 창구가 미기재로 본다
    if not draft.get("household") or "가구" not in draft.get("household", ""):
        codes.append("household_missing")
    if not re.fullmatch(r"01[016789]-\d{3,4}-\d{4}", draft.get("phone", "") or ""):
        codes.append("phone_invalid")
    return codes
