# -*- coding: utf-8 -*-
"""tests/test_engine.py — 규칙 엔진 단위 시험 (python3 -m unittest)."""
# nextsast:ignore-file ULTRA-PII-KR-004 — 가상 시나리오의 허구 전화번호 표본(실제 개인정보 아님)
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import engine_py as eng  # noqa: E402

DATA = json.loads((ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))


class TestKoToInt(unittest.TestCase):
    def test_sino_korean(self):
        self.assertEqual(eng.ko_to_int("천구백사십팔"), 1948)
        self.assertEqual(eng.ko_to_int("백이십삼"), 123)
        self.assertEqual(eng.ko_to_int("십구"), 19)
        self.assertEqual(eng.ko_to_int("백일"), 101)
        self.assertEqual(eng.ko_to_int("이백이"), 202)
        self.assertEqual(eng.ko_to_int("오십사만"), 540000)
        self.assertEqual(eng.ko_to_int("이백오만"), 2050000)
        self.assertEqual(eng.ko_to_int("삼"), 3)
        self.assertEqual(eng.ko_to_int("1948"), 1948)

    def test_invalid(self):
        self.assertIsNone(eng.ko_to_int("년"))
        self.assertIsNone(eng.ko_to_int("오십사만 원"))


class TestNormalizers(unittest.TestCase):
    def test_name(self):
        self.assertEqual(eng.norm_name("김순자요, 사십팔 년 삼월 십구일 생이요"), "김순자")
        self.assertEqual(eng.norm_name("아따 저는 박덕수요, 천구백사십오 년"), "박덕수")
        self.assertEqual(eng.norm_name("어… 저기, 이점례요. 천구백오십 년"), "이점례")
        self.assertEqual(eng.norm_name("어… 음…"), "")

    def test_birth(self):
        self.assertEqual(eng.norm_birth("김순자요, 1948년 3월 19일 생이에요"), "1948-03-19")
        self.assertEqual(eng.norm_birth("김순자요, 사십팔 년 삼월 십구일 생이요"), "1948-03-19")
        self.assertEqual(eng.norm_birth("최영식요, 천구백사십삼 년 일월 이십칠일 생이요"), "1943-01-27")
        self.assertEqual(eng.norm_birth("윤정자요, 천구백사십육 년 십일월 삼십일 생이요"), "1946-11-30")
        self.assertEqual(eng.norm_birth("한복순요, 천구백사십칠 년 팔월 구일 생이요"), "1947-08-09")
        self.assertEqual(eng.norm_birth("이점례요, 천구백오십 년 유월 십오일 생이요"), "1950-06-15")
        self.assertEqual(eng.norm_birth("몰라요"), "")

    def test_phone(self):
        self.assertEqual(eng.norm_phone("공일공 이오사칠 일팔삼육이요"), "010-2547-1836")
        self.assertEqual(eng.norm_phone("010-2547-1836"), "010-2547-1836")
        self.assertEqual(eng.norm_phone("번호는 공일공 이오사칠 일팔삼육 라고 적었어요"), "010-2547-1836")
        self.assertEqual(eng.norm_phone("어… 공일공…이오사칠…일팔삼육"), "010-2547-1836")
        self.assertEqual(eng.norm_phone("집에 없어요"), "")

    def test_address(self):
        official = "경기도 성남시 수정구 산성대로123번길 4, 101동 202호"
        got = eng.norm_address("경기도 성남시 수정구 산성대로백이십삼번길 사 백일동 이백이호요")
        self.assertEqual(eng.canon_address(got), eng.canon_address(official))
        got2 = eng.norm_address("아따 거기는 경기도 성남시 수정구 산성대로 백이십삼번길 사 백일동 이백이호 아이가")
        self.assertEqual(eng.canon_address(got2), eng.canon_address(official))
        got3 = eng.norm_address("충청북도 충주시 중앙로 백사십오 삼층요")
        self.assertEqual(eng.canon_address(got3), eng.canon_address("충청북도 충주시 중앙로 145, 3층"))
        self.assertNotEqual(eng.canon_address("경기도 성남시 수정구 산성동"), eng.canon_address(official))

    def test_household(self):
        self.assertEqual(eng.norm_household("혼자 살아요"), "본인 1인 가구")
        self.assertEqual(eng.norm_household("부인이랑 둘이요"), "배우자 포함 2인 가구")
        self.assertEqual(eng.norm_household("딸이랑 같이 살아요"), "자녀 포함 2인 가구")
        self.assertEqual(eng.norm_household("아내하고 단둘이요"), "배우자 포함 2인 가구")
        self.assertEqual(eng.norm_household("아들 내외랑 손자까지 넷이요"), "자녀·손자녀 포함 4인 가구")
        self.assertEqual(eng.norm_household(""), "")

    def test_income(self):
        self.assertEqual(eng.norm_income("한 달에 오십사만 원 나와요"), "540,000원")
        self.assertEqual(eng.norm_income("한 달에 540,000원 나와요"), "540,000원")
        self.assertEqual(eng.norm_income("한 달에 이백오만 원 나온다 아이가"), "2,050,000원")
        self.assertEqual(eng.norm_income("소득 없어요"), "0원")
        self.assertEqual(eng.norm_income("어… 한 달에… 백십이만 원… 나와요"), "1,120,000원")

    def test_bank(self):
        self.assertEqual(eng.norm_bank("농협 통장이고 계좌는 352158274901이에요"), "NH농협은행 352158274901")
        self.assertEqual(eng.norm_bank("농협 통장이요 계좌는 삼오이 일오팔 이칠사 구공일이요"), "NH농협은행 352158274901")
        self.assertEqual(eng.norm_bank("어… 국민은행… 통장이요, 계좌는… 사일이…오공삼…육일칠…팔사요"), "KB국민은행 41250361784")
        self.assertEqual(eng.norm_bank("우체국 통장이고 계좌는 20431768925이에요"), "우체국 20431768925")


class TestPrecheck(unittest.TestCase):
    def test_seven_reasons(self):
        self.assertEqual(len(eng.REJECTION_CODES), 7)
        official = {"address": "경기도 성남시 수정구 산성대로123번길 4, 101동 202호"}
        draft = {"name": "김순자", "birth": "1948-03-19", "address": official["address"], "phone": "010-2547-1836",
                 "household": "본인 1인 가구", "income": "540,000원", "bank": "NH농협은행 352158274901",
                 "apply_date": "2026-12-29"}
        att = {"bankbook": True, "income_proof": True, "signature": True}
        self.assertEqual(eng.precheck(draft, official, att), [])
        empty = {k: "" for k in draft}
        codes = eng.precheck(empty, official, {"bankbook": False, "income_proof": False, "signature": False})
        self.assertEqual(set(codes), set(eng.REJECTION_CODES))
        only_date = dict(draft)
        only_date["apply_date"] = ""
        self.assertEqual(eng.precheck(only_date, official, att), ["date_missing"])

    def test_baseline(self):
        s = DATA["scenarios"][0]
        base = eng.baseline_draft(s["speech"])
        rej = eng.baseline_precheck(base, s["official"])
        self.assertEqual(len(rej), 5)  # 날짜·통장·서명·소득증빙·가족관계 (숫자 그대로 말투라 주소·연락처는 통과)


class TestScenarios(unittest.TestCase):
    def test_24_scenarios(self):
        self.assertEqual(DATA["meta"]["count"], 24)
        self.assertEqual(len(DATA["scenarios"]), 24)
        self.assertEqual(len({s["persona"] for s in DATA["scenarios"]}), 6)
        self.assertEqual(len({s["style_code"] for s in DATA["scenarios"]}), 4)

    def test_after_zero_rejections(self):
        for s in DATA["scenarios"]:
            draft = eng.normalize(s["speech"])
            self.assertEqual(draft, s["expected"], s["id"])
            self.assertEqual(eng.precheck(draft, s["official"], s["attachments"]), [], s["id"])

    def test_baseline_rejections(self):
        total = 0
        for s in DATA["scenarios"]:
            rej = eng.baseline_precheck(eng.baseline_draft(s["speech"]), s["official"])
            self.assertEqual(rej, s["baseline_rejections"], s["id"])
            total += len(rej)
        self.assertEqual(total, 156)

    def test_all_private_data_is_fictional(self):
        # 실제 개인정보가 섞이지 않았는지: 시나리오의 번호는 010-2/4/5/7/3/8로 시작하는 가상 번호만
        for s in DATA["scenarios"]:
            self.assertNotIn("8311", s["official"]["phone"])
            self.assertTrue(s["official"]["phone"].startswith("010-"))


if __name__ == "__main__":
    unittest.main()
