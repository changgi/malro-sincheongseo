/* 말로 쓰는 신청서 — 규칙 엔진 (브라우저용, 외부 호출 없음).
 * scripts/engine_py.py 와 같은 규칙이다. 두 구현의 출력이 24개 시나리오에서
 * 모두 같은지는 tests/e2e_ui.py 가 브라우저 안에서 직접 대조한다.
 */
(function (global) {
  "use strict";

  const DIGIT = { 영: 0, 공: 0, 일: 1, 이: 2, 삼: 3, 사: 4, 오: 5, 육: 6, 륙: 6, 칠: 7, 팔: 8, 구: 9 };
  const UNIT = { 십: 10, 백: 100, 천: 1000 };
  const NATIVE_TENS = { 열: 10, 스물: 20, 스무: 20, 서른: 30, 마흔: 40, 쉰: 50, 예순: 60, 일흔: 70, 여든: 80, 아흔: 90 };
  const NATIVE_ONES = { 하나: 1, 한: 1, 둘: 2, 두: 2, 셋: 3, 세: 3, 넷: 4, 네: 4, 다섯: 5, 여섯: 6, 일곱: 7, 여덟: 8, 아홉: 9 };
  const NATIVE_DAYS = { 하루: 1, 이틀: 2, 사흘: 3, 나흘: 4, 닷새: 5, 엿새: 6, 이레: 7, 여드레: 8, 아흐레: 9, 열흘: 10 };
  const MONTH_SPECIAL = { 시월: 10, 십월: 10, 유월: 6, 육월: 6, 정월: 1 };

  const NAME_STOP = new Set(["어", "음", "저기", "저는", "제", "제가", "이름은", "성함은", "아따",
    "뭐라카노", "그", "자", "여보세요", "안녕하세요", "저", "나", "제이름은"]);
  const NAME_SUFFIXES = ["이라고요", "이라고", "입니다", "이에요", "예요", "이라예요", "이오", "이요", "라고요", "라고", "요"];
  const ADDR_SUFFIXES = ["이라고요", "아이가", "이라예요", "이에요", "입니다", "이요", "이오", "요"];

  const BANKS = [
    ["NH농협은행", ["농협", "축협", "NH"]],
    ["KB국민은행", ["국민", "KB"]],
    ["신한은행", ["신한"]],
    ["우체국", ["우체국", "우정"]],
    ["IBK기업은행", ["기업", "IBK"]],
    ["하나은행", ["하나"]],
    ["Sh수협은행", ["수협"]],
    ["카카오뱅크", ["카카오", "카뱅"]],
    ["토스뱅크", ["토스"]],
  ];
  const REL_GROUPS = [
    ["배우자", ["남편", "영감", "아내", "마누라", "부인", "와이프", "배우자"]],
    ["자녀", ["아들", "딸", "자녀", "며느리", "사위", "애들"]],
    ["손자녀", ["손자", "손녀"]],
    ["부모", ["어머니", "아버지", "엄마", "아빠", "모친", "부친", "부모"]],
  ];
  const COUNT_WORDS = { 하나: 1, 한: 1, "1": 1, 둘: 2, 두: 2, "2": 2, 셋: 3, 세: 3, "3": 3, 넷: 4, 네: 4, "4": 4, 다섯: 5, "5": 5, 여섯: 6, "6": 6 };

  const REJECTION_CODES = ["date_missing", "address_mismatch", "bankbook_missing", "signature_missing", "income_proof_missing", "household_missing", "phone_invalid"];
  const REJECTION_LABEL = {
    date_missing: "날짜 누락", address_mismatch: "주소 불일치", bankbook_missing: "통장 사본 없음",
    signature_missing: "서명 없음", income_proof_missing: "소득 증빙 없음", household_missing: "가족관계 미기재",
    phone_invalid: "연락처 형식 오류",
  };
  const REJECTION_HINT = {
    date_missing: "신청일은 오늘 날짜로 자동으로 들어갑니다.",
    address_mismatch: "등본 주소와 같은지 대조합니다. 동·번길·동·호까지 말씀해 주세요.",
    bankbook_missing: "통장 사본을 챙겼는지 물어보세요.",
    signature_missing: "서명(도장)을 받았는지 확인하세요.",
    income_proof_missing: "소득 증빙(수급자 확인서·거래내역)을 챙겼는지 물어보세요.",
    household_missing: "같이 사는 가족을 물어보세요(혼자/배우자/자녀 등).",
    phone_invalid: "연락처를 010-0000-0000 꼴로 읽어 주세요.",  // nextsast:ignore ULTRA-PII-KR-004 — 안내 문구 자리표시자(실제 전화번호 아님)
  };

  function koToInt(s) {
    if (s === null || s === undefined) return null;
    s = String(s).trim();
    if (!s) return null;
    if (/^\d+$/.test(s)) return parseInt(s, 10);
    let total = 0;
    let cur = 0;
    const chars = Array.from(s);
    if (chars.length > 1 && NATIVE_TENS[chars[0]] !== undefined && NATIVE_ONES[chars.slice(1).join("")] !== undefined) {
      return NATIVE_TENS[chars[0]] + NATIVE_ONES[chars.slice(1).join("")];
    }
    for (const ch of chars) {
      if (NATIVE_TENS[ch] !== undefined) total += NATIVE_TENS[ch];
      else if (DIGIT[ch] !== undefined) cur = DIGIT[ch];
      else if (UNIT[ch] !== undefined) { total += (cur || 1) * UNIT[ch]; cur = 0; }
      else if (ch === "만") { total = (total + cur) * 10000; cur = 0; }
      else return null;
    }
    return total + cur;
  }

  function stripSuffix(tok, suffixes) {
    let changed = true;
    while (changed && tok.length > 2) {
      changed = false;
      for (const suf of suffixes) {
        if (tok.endsWith(suf) && tok.length - suf.length >= 2) {
          tok = tok.slice(0, tok.length - suf.length);
          changed = true;
          break;
        }
      }
    }
    return tok;
  }

  function normName(s) {
    const text = (s || "").replace(/[….,?!~·]/g, " ");
    for (const raw of text.split(/\s+/)) {
      const t0 = raw.trim();
      if (!t0 || NAME_STOP.has(t0)) continue;
      if (!/^[가-힣]{2,6}$/.test(t0)) continue;
      const t = stripSuffix(t0, NAME_SUFFIXES);
      if (t.length >= 2 && t.length <= 4 && !NAME_STOP.has(t)) return t;
    }
    return "";
  }

  function normBirth(s) {
    const t = (s || "").replace(/…/g, " ");
    let y = null, mo = null, d = null, m;
    if ((m = t.match(/(\d{4})\s*년/))) y = parseInt(m[1], 10);
    else if ((m = t.match(/(\d{2})\s*년/))) y = parseInt(m[1], 10) + 1900;
    else if ((m = t.match(/([가-힣]{2,8})\s*년/))) {
      y = koToInt(m[1]);
      if (y !== null && y < 100) y += 1900;
    }
    if ((m = t.match(/(시월|십월|유월|육월|정월)/))) mo = MONTH_SPECIAL[m[1]];
    else if ((m = t.match(/(\d{1,2})\s*월/))) mo = parseInt(m[1], 10);
    else if ((m = t.match(/([가-힣]{1,3})\s*(?:월|달)/))) {
      const w = m[1];
      if (MONTH_SPECIAL[w] !== undefined) mo = MONTH_SPECIAL[w];
      else if (NATIVE_TENS[w] !== undefined) mo = NATIVE_TENS[w];
      else if (NATIVE_ONES[w] !== undefined) mo = NATIVE_ONES[w];
      else mo = koToInt(w);
    }
    if ((m = t.match(/(\d{1,2})\s*(?:일|날)(?!월)/))) d = parseInt(m[1], 10);
    else if ((m = t.match(/([가-힣]{1,3})\s*(?:일|날)(?!월)/))) {
      const w = m[1];
      if (NATIVE_DAYS[w] !== undefined) d = NATIVE_DAYS[w];
      else if (NATIVE_ONES[w] !== undefined) d = NATIVE_ONES[w];
      else d = koToInt(w);
    }
    if (y === null || mo === null || d === null) return "";
    if (!(y >= 1900 && y <= 2015 && mo >= 1 && mo <= 12 && d >= 1 && d <= 31)) return "";
    return String(y).padStart(4, "0") + "-" + String(mo).padStart(2, "0") + "-" + String(d).padStart(2, "0");
  }

  function digitRuns(s) {
    const runs = [];
    for (let tok of (s || "").trim().split(/\s+/)) {
      tok = tok.replace(/[^0-9가-힣-]/g, "");
      if (!tok) continue;
      for (const suf of ["이라고요", "이라예요", "이에요", "입니다", "이요", "이오", "요", "라고", "라예요", "예요"]) {
        if (tok.endsWith(suf) && tok.length > suf.length) { tok = tok.slice(0, tok.length - suf.length); break; }
      }
      if (tok && Array.from(tok).every((c) => DIGIT[c] !== undefined || (c >= "0" && c <= "9") || c === "-")) runs.push(tok);
    }
    return runs;
  }

  function normPhone(s) {
    let digits = "";
    for (const r of digitRuns(s)) for (const c of Array.from(r)) {
      if (DIGIT[c] !== undefined) digits += String(DIGIT[c]);
      else if (c >= "0" && c <= "9") digits += c;
    }
    digits = digits.replace(/\D/g, "");
    if (digits.length === 11 && digits.startsWith("01")) {
      return digits.slice(0, 3) + "-" + digits.slice(3, 7) + "-" + digits.slice(7);
    }
    return "";
  }

  function normAddress(s) {
    let t = (s || "").replace(/…/g, " ").replace(/\n/g, " ");
    t = t.replace(/[,.?!~·]/g, " ");
    let toks = t.split(/\s+/).filter(Boolean);
    while (toks.length) {
      let last = toks[toks.length - 1];
      for (const suf of ADDR_SUFFIXES) {
        if (last.endsWith(suf) && last.length >= suf.length) { last = last.slice(0, last.length - suf.length); break; }
      }
      if (last) { toks[toks.length - 1] = last; break; }
      toks.pop();
    }
    let start = null;
    for (let i = 0; i < toks.length; i++) {
      if (/(특별시|광역시|도|시)$/.test(toks[i])) { start = i; break; }
    }
    if (start === null) start = 0;
    toks = toks.slice(start);
    const out = [];
    for (let tok of toks) {
      const prev = out.length ? out[out.length - 1] : "";
      tok = tok.replace(/([영공일이삼사오육륙칠팔구십백천]+)(번길|번지|동|호|가|층|길)/g, (_, num, unit) => koToInt(num) + unit);
      if (/^[영공일이삼사오육륙칠팔구십백천]+$/.test(tok) && /(로|길)$/.test(prev)) tok = String(koToInt(tok));
      out.push(tok);
    }
    return out.join(" ");
  }

  function canonAddress(s) {
    return (s || "").replace(/[\s,.·]/g, "").replace(/번지/g, "");
  }

  function normHousehold(s) {
    const t = (s || "").trim();
    if (!t) return "";
    if (/혼자|혹자|독거|나\s*하나|한\s*사람|혼밥|싱글/.test(t)) return "본인 1인 가구";
    const rels = REL_GROUPS.filter(([, kws]) => kws.some((k) => t.includes(k))).map(([name]) => name);
    let n = null, m;
    if ((m = t.match(/(하나|한|둘|두|셋|세|넷|네|다섯|여섯|[1-6])\s*(?:명|식구|사람|가구)/))) n = COUNT_WORDS[m[1]];
    else if ((m = t.match(/(둘이|단둘이|셋이|넷이)/))) n = m[1].includes("둘") ? 2 : (m[1].includes("셋") ? 3 : 4);
    if (n === null) n = rels.length ? 1 + rels.length : null;
    if (n === null) return "";
    if (n === 1) return "본인 1인 가구";
    if (!rels.length) return "본인 포함 " + n + "인 가구";
    return rels.join("·") + " 포함 " + n + "인 가구";
  }

  function normIncome(s) {
    const t = (s || "").replace(/,/g, "");
    if (/소득[이가]?\s*없|없어|없어요|없습니다|(?<![0-9])0\s*원|영원|제로/.test(t)) return "0원";
    const m = t.match(/([0-9가-힣]+?)\s*원/);
    if (!m) return "";
    const w = m[1].replace(/[^0-9가-힣]/g, "");
    const mm = w.match(/[0-9영공일이삼사오육륙칠팔구십백천만]+$/);
    if (!mm) return "";
    const n = koToInt(mm[0]);
    if (n === null) return "";
    return n.toLocaleString("en-US") + "원";
  }

  function normBank(s) {
    const t = s || "";
    const hit = BANKS.find(([, kws]) => kws.some((k) => t.includes(k)));
    if (!hit) return "";
    const bank = hit[0];
    let digits = "";
    for (const r of digitRuns(t)) for (const c of Array.from(r)) {
      if (DIGIT[c] !== undefined) digits += String(DIGIT[c]);
      else if (c >= "0" && c <= "9") digits += c;
    }
    digits = digits.replace(/\D/g, "");
    if (digits.length < 9) return bank;
    return bank + " " + digits;
  }

  function normalize(speech, today) {
    return {
      name: normName(speech.name_birth || ""),
      birth: normBirth(speech.name_birth || ""),
      address: normAddress(speech.address || ""),
      phone: normPhone(speech.phone || ""),
      household: normHousehold(speech.household || ""),
      income: normIncome(speech.income || ""),
      bank: normBank(speech.bank || ""),
      apply_date: today || "",
    };
  }

  function precheck(draft, official, attachments) {
    const codes = [];
    if (!/^\d{4}-\d{2}-\d{2}$/.test(draft.apply_date || "")) codes.push("date_missing");
    if (!draft.address || canonAddress(draft.address) !== canonAddress(official.address || "")) codes.push("address_mismatch");
    if (!attachments.bankbook) codes.push("bankbook_missing");
    if (!attachments.signature) codes.push("signature_missing");
    if (!attachments.income_proof) codes.push("income_proof_missing");
    if (!draft.household) codes.push("household_missing");
    if (!/^01[016789]-\d{3,4}-\d{4}$/.test(draft.phone || "")) codes.push("phone_invalid");
    return codes;
  }

  global.MalroEngine = {
    koToInt, normName, normBirth, normPhone, normAddress, canonAddress, normHousehold,
    normIncome, normBank, normalize, precheck, REJECTION_CODES, REJECTION_LABEL, REJECTION_HINT,
  };
})(window);
