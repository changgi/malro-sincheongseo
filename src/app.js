/* 말로 쓰는 신청서 — 화면 애플리케이션. 외부 호출 없음: data/scenarios.json 만 읽는다. */
(function () {
  "use strict";
  const E = window.MalroEngine;
  const $ = (id) => document.getElementById(id);

  const FIELD_IDS = {
    name_birth: "q-namebirth",
    address: "q-address",
    phone: "q-phone",
    household: "q-household",
    income: "q-income",
    bank: "q-bank",
  };
  const SHEET_FIELDS = [
    ["name", "신청인 성명", "1번 성함을 물어보세요"],
    ["birth", "생년월일", "1번 생년월일을 물어보세요"],
    ["address", "주소", "2번 주소를 물어보세요"],
    ["phone", "연락처", "3번 전화번호를 다시 읽어 주세요"],
    ["household", "가구원 관계", "4번 같이 사는 가족을 물어보세요"],
    ["income", "월 소득", "5번 한 달 소득을 물어보세요"],
    ["bank", "지급 계좌", "6번 통장을 물어보세요"],
    ["apply_date", "신청일", "날짜가 비었습니다"],
  ];

  const state = {
    data: null,
    report: null,
    current: null,
    att: { bankbook: false, income_proof: false, signature: false },
    shown: false,
  };

  function speechFromInputs() {
    const out = {};
    for (const key of Object.keys(FIELD_IDS)) out[key] = $(FIELD_IDS[key]).value;
    return out;
  }

  function loadScenario(s) {
    state.current = s;
    for (const key of Object.keys(FIELD_IDS)) $(FIELD_IDS[key]).value = s.speech[key] || "";
    $("off-name").textContent = s.official.name;
    $("off-birth").textContent = s.official.birth;
    $("off-address").textContent = s.official.address;
    state.att = {
      bankbook: !!s.attachments.bankbook,
      income_proof: !!s.attachments.income_proof,
      signature: !!s.attachments.signature,
    };
    syncToggles();
    $("demo-status").textContent =
      s.id + " · " + s.persona + " (" + s.age + "세, " + s.region + ") · " + s.style + " — 일곱 문항을 불러왔습니다.";
    state.shown = false;
    $("draft-result").hidden = true;
    $("btn-print").disabled = true;
    document.querySelectorAll(".q-preview").forEach((el) => el.remove());
  }

  function syncToggles() {
    $("att-bankbook").setAttribute("aria-checked", String(state.att.bankbook));
    $("att-income").setAttribute("aria-checked", String(state.att.income_proof));
    $("att-signature").setAttribute("aria-checked", String(state.att.signature));
  }

  function renderDraft() {
    if (!state.current) return;
    const s = state.current;
    const today = state.data.meta.today;
    const draft = E.normalize(speechFromInputs(), today);
    const rej = E.precheck(draft, s.official, state.att);
    const rejSet = new Set(rej);

    // 문항별 정리 결과 미리보기
    const preview = {
      name_birth: [draft.name, draft.birth].filter(Boolean).join(" · "),
      address: draft.address,
      phone: draft.phone,
      household: draft.household,
      income: draft.income,
      bank: draft.bank,
    };
    for (const key of Object.keys(preview)) {
      const card = document.querySelector('.q[data-q="' + key + '"]');
      let p = card.querySelector(".q-preview");
      if (!p) {
        p = document.createElement("p");
        p.className = "q-preview";
        card.appendChild(p);
      }
      p.textContent = preview[key] ? "→ 신청서에는 이렇게 들어갑니다: " + preview[key] : "→ 아직 비었습니다. 다시 물어보세요.";
      p.classList.toggle("empty", !preview[key]);
    }

    // 초안 표
    const dl = $("sheet-fields");
    dl.textContent = "";
    let missingCount = 0;
    for (const [key, label, hint] of SHEET_FIELDS) {
      const row = document.createElement("div");
      const dt = document.createElement("dt");
      dt.textContent = label;
      const dd = document.createElement("dd");
      let value = draft[key] || "";
      let bad = !value;
      if (key === "address" && value && rejSet.has("address_mismatch")) bad = true;
      if (key === "phone" && value && rejSet.has("phone_invalid")) bad = true;
      if (bad) {
        missingCount += 1;
        row.className = "missing";
        dd.textContent = value ? value : "빠진 칸 — " + hint;
        if (value) {
          const b = document.createElement("span");
          b.className = "badge-missing";
          b.textContent = key === "address" ? "등본 주소와 다름" : "형식 확인";
          dd.appendChild(b);
        }
      } else {
        dd.textContent = value;
      }
      row.appendChild(dt);
      row.appendChild(dd);
      dl.appendChild(row);
    }
    $("sheet-sign-mark").textContent = state.att.signature ? "서명(도장) 확인됨" : "(미서명)";
    $("sheet-sign-mark").style.color = state.att.signature ? "var(--good)" : "var(--bad)";

    // 반려 사유 7종
    const ol = $("precheck-list");
    ol.textContent = "";
    for (const code of E.REJECTION_CODES) {
      const li = document.createElement("li");
      const failed = rejSet.has(code);
      li.className = failed ? "fail" : "pass";
      const mark = document.createElement("span");
      mark.className = "mark";
      mark.setAttribute("aria-hidden", "true");
      mark.textContent = failed ? "✕" : "✓";
      const body = document.createElement("span");
      const name = document.createElement("span");
      name.className = "name";
      name.textContent = E.REJECTION_LABEL[code] + (failed ? " — 반려됩니다" : " — 통과");
      body.appendChild(name);
      if (failed) {
        const hint = document.createElement("span");
        hint.className = "hint";
        hint.textContent = E.REJECTION_HINT[code];
        body.appendChild(hint);
      }
      li.appendChild(mark);
      li.appendChild(body);
      ol.appendChild(li);
    }

    const banner = $("draft-banner");
    if (rej.length === 0) {
      banner.className = "banner";
      banner.textContent = "반려 사유 0건 · 빠진 칸 " + missingCount + "곳 — 이대로 접수할 수 있어요.";
    } else {
      banner.className = "banner warn";
      banner.textContent = "빠진 칸 " + missingCount + "곳 · 반려 사유 " + rej.length + "건 — 빨간 칸을 채우거나 다시 물어보세요.";
    }

    $("draft-result").hidden = false;
    $("btn-print").disabled = false;
    state.shown = true;
  }

  function showDraft() {
    renderDraft();
    const el = $("draft-result");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (el.scrollIntoView) el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  }

  function bind() {
    $("scenario-select").addEventListener("change", (ev) => {
      const s = state.data.scenarios.find((x) => x.id === ev.target.value);
      if (s) loadScenario(s);
    });
    $("btn-load").addEventListener("click", () => {
      const s = state.data.scenarios.find((x) => x.id === $("scenario-select").value);
      if (s) loadScenario(s);
      $("form").scrollIntoView({ block: "start" });
    });
    $("btn-example").addEventListener("click", () => {
      if (state.current) loadScenario(state.current);
    });
    $("btn-draft").addEventListener("click", showDraft);
    $("btn-print").addEventListener("click", () => window.print());

    const toggles = [
      ["att-bankbook", "bankbook"],
      ["att-income", "income_proof"],
      ["att-signature", "signature"],
    ];
    for (const [id, key] of toggles) {
      $(id).addEventListener("click", () => {
        state.att[key] = !state.att[key];
        syncToggles();
        if (state.shown) renderDraft();
      });
    }
    for (const key of Object.keys(FIELD_IDS)) {
      $(FIELD_IDS[key]).addEventListener("input", () => {
        if (state.shown) renderDraft();
      });
    }
    // 폼 안에서 Enter 로 새로고침되지 않게
    $("form").addEventListener("submit", (ev) => ev.preventDefault());
  }

  async function init() {
    bind();
    try {
      const res = await fetch("data/scenarios.json");
      state.data = await res.json();
    } catch (err) {
      $("demo-status").textContent = "시나리오를 불러오지 못했습니다: " + err;
      return;
    }
    $("today-label").textContent = state.data.meta.today;
    const sel = $("scenario-select");
    sel.textContent = "";
    for (const s of state.data.scenarios) {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = s.id + " · " + s.persona + " (" + s.age + "세) · " + s.style;
      sel.appendChild(opt);
    }
    loadScenario(state.data.scenarios[0]);
    // 테스트·검증에서 쓰도록 엔진과 상태를 노출한다
    window.__malro = { state, loadScenario, renderDraft };
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
