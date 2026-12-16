(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const data = JSON.parse($("#flow-data").textContent);
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } },
    del(k) { try { localStorage.removeItem(k); } catch (e) {} },
  };

  const toastEl = $("#toast");
  const toast = (text) => {
    toastEl.textContent = text;
    toastEl.classList.add("show");
    clearTimeout(toast.t);
    toast.t = setTimeout(() => toastEl.classList.remove("show"), 2600);
  };

  // ------------------------------------------------------------ nav

  const NAV = "flow-nav-collapsed";
  const setNav = (v) => {
    document.body.classList.toggle("collapsed", v);
    store.set(NAV, v ? "1" : "");
  };
  $("#navtoggle").addEventListener("click", () => setNav(!document.body.classList.contains("collapsed")));
  document.addEventListener("keydown", (e) => {
    if (e.key === "[" && !/input|textarea|select/i.test(e.target.tagName)) setNav(!document.body.classList.contains("collapsed"));
  });

  // ------------------------------------------------------------ references

  const peek = $("#peek");
  // The box stays while the pointer travels from the link onto it, so a long preview can be scrolled.
  const hidePeek = () => { clearTimeout(hidePeek.t); hidePeek.t = setTimeout(() => { peek.hidden = true; }, 300); };
  peek.addEventListener("mouseenter", () => clearTimeout(hidePeek.t));
  peek.addEventListener("mouseleave", hidePeek);
  document.addEventListener("mouseover", (e) => {
    const a = e.target.closest && e.target.closest("a.ref[data-raw]");
    if (!a || peek.contains(a)) return;
    clearTimeout(hidePeek.t);
    peek.scrollTop = 0;
    const item = (data.refs || {})[a.dataset.raw];
    peek.innerHTML = item
      ? `<div class="where">${esc(item.where)}</div><b>${item.title}</b><div>${item.body || ""}</div>`
      : `<b>${esc(a.dataset.raw)}</b>찾을 수 없는 참조예요`;
    const r = a.getBoundingClientRect();
    peek.hidden = false;
    const w = peek.offsetWidth, h = peek.offsetHeight;
    peek.style.left = Math.min(window.innerWidth - w - 12, Math.max(12, r.left)) + "px";
    peek.style.top = (r.bottom + h + 12 > window.innerHeight ? r.top - h - 8 : r.bottom + 8) + "px";
  });
  document.addEventListener("mouseout", (e) => {
    if (e.target.closest && e.target.closest("a.ref") && !peek.contains(e.target)) hidePeek();
  });

  // ------------------------------------------------------------ SOT map

  $$(".fig").forEach((fig) => {
    const w = Number(fig.dataset.w), h = Number(fig.dataset.h);
    const landscape = fig.closest(".cols") && fig.closest(".cols").classList.contains("landscape");
    fig.style.width = landscape ? `min(100%, ${w}px, calc((48vh - 32px) * ${w / h}))` : `min(100%, ${w}px)`;
    $$(".pin", fig).forEach((p) => {
      p.style.left = p.dataset.x + "%";
      p.style.top = p.dataset.y + "%";
    });
  });
  const hot = (i, scrollFig) => {
    $$(".pin.hot, tr.hot").forEach((e) => e.classList.remove("hot"));
    const p = $(`.pin[data-i="${i}"]`), rows = $$(`tr[data-i="${i}"]`);
    if (!p || !rows.length) return;
    p.classList.add("hot");
    rows.forEach((r) => r.classList.add("hot"));
    const shot = p.closest(".shot");
    if (scrollFig && shot) shot.scrollTop = p.offsetTop - shot.clientHeight / 2;
  };
  $$("tbody tr[data-i]").forEach((r) => r.addEventListener("mouseenter", () => hot(r.dataset.i, true)));
  $$(".pin").forEach((p) => p.addEventListener("click", () => {
    const r = $(`tr[data-i="${p.dataset.i}"]`);
    if (r) r.scrollIntoView({ behavior: "smooth", block: "center" });
    hot(p.dataset.i, false);
  }));

  // ------------------------------------------------------------ export menu

  $$("[data-share]").forEach((b) => b.addEventListener("click", async () => {
    const ok = await copyPlain((data.share || {})[b.dataset.share] || "");
    toast(ok ? "복사했어요 · 슬랙 본문이나 지라 댓글에 붙여 넣으면 돼요" : "복사하지 못했어요");
  }));
  document.addEventListener("click", (e) => {
    const menu = $("details.export[open]");
    if (menu && !menu.contains(e.target)) menu.open = false;
  });

  // ------------------------------------------------------------ jump to #id

  const reveal = (el) => {
    for (let d = el.closest("details"); d; d = d.parentElement && d.parentElement.closest("details")) d.open = true;
  };

  const jump = (smooth) => {
    const id = decodeURIComponent(location.hash.slice(1));
    const el = id && document.getElementById(id);
    if (!el) return;
    reveal(el);
    const small = el.matches("li, tr, .q");
    el.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: small ? "center" : "start" });
    if (el.matches("tr[data-i]")) hot(el.dataset.i, true);
    el.classList.remove("flash");
    void el.offsetWidth;
    el.classList.add("flash");
  };
  window.addEventListener("hashchange", () => jump(true));
  if (location.hash) requestAnimationFrame(() => jump(false));

  // ------------------------------------------------------------ answers

  const A = data.answers;
  if (!A) return;
  const KEY = "flow:" + decodeURIComponent(location.pathname.replace(/[^/]*$/, ""));
  const chromium = !!navigator.userAgentData;
  const readState = () => {
    try { return JSON.parse(store.get(KEY) || "null"); } catch (e) { return null; }
  };
  let st = readState();
  if (st && (st.updatedAt || 0) <= (A.pulledAt || 0)) {
    store.del(KEY);
    st = null;
  }
  st = st || { v: 1, task: A.task, updatedAt: 0, answers: {}, checks: {} };

  const DEFAULT_OPTS = [{ value: "yes", label: "추천대로" }, { value: "no", label: "다르게" }];
  const optsOf = (q) => [...(q.options && q.options.length ? q.options : DEFAULT_OPTS), { value: "unsure", label: "더 설명해줘" }];
  const FIELDS = ["choice", "why", "note", "followUp", "copy"];
  const sameAnswer = (a, b) => FIELDS.every((k) => (a[k] || "") === (b[k] || ""));

  let saveFailed = false;
  const save = () => {
    st.updatedAt = Date.now();
    const empty = !Object.keys(st.answers).length && !Object.keys(st.checks).length;
    if (empty) store.del(KEY);
    else if (!store.set(KEY, JSON.stringify(st))) {
      saveFailed = true;
      toast("이 브라우저에 저장하지 못했어요 · '답 복사'를 써 주세요");
    }
    paint();
  };

  $$(".q[data-tag]").forEach((card) => {
    const tag = card.dataset.tag;
    const local = st.answers[tag];
    if (local) {
      $$("input[type=radio]", card).forEach((i) => { i.checked = i.value === local.choice; });
      $$("textarea[data-f]", card).forEach((ta) => { ta.value = local[ta.dataset.f] || ""; });
      const more = $("details.q-more", card);
      if (more) reveal(more);
    }
    const update = () => {
      const now = {
        choice: ($("input[type=radio]:checked", card) || {}).value || "",
        why: ($("textarea[data-f=why]", card) || { value: "" }).value.trim(),
        note: $("textarea[data-f=note]", card).value.trim(),
        followUp: $("textarea[data-f=followUp]", card).value.trim(),
        copy: ($("textarea[data-f=copy]", card) || { value: "" }).value.trim(),
      };
      if (sameAnswer(now, (A.questions[tag] || {}).answer || {})) delete st.answers[tag];
      else st.answers[tag] = now;
      save();
    };
    $$("input[type=radio]", card).forEach((i) => i.addEventListener("change", update));
    $$("textarea[data-f]", card).forEach((ta) => ta.addEventListener("input", update));
  });

  $$("input[data-check]").forEach((input) => {
    const id = input.dataset.check;
    if (id in st.checks) input.checked = st.checks[id];
    input.addEventListener("change", () => {
      if (input.checked === !!(A.checks[id] || {}).done) delete st.checks[id];
      else st.checks[id] = input.checked;
      save();
    });
  });

  const fmt = (t) => {
    const d = new Date(t), p = (n) => String(n).padStart(2, "0");
    return `${d.getMonth() + 1}/${d.getDate()} ${p(d.getHours())}:${p(d.getMinutes())}`;
  };

  const savebar = $("#savebar");
  const hasForms = $$(".q[data-tag], input[data-check]").length > 0;

  const answerOf = (tag) => st.answers[tag] || (A.questions[tag] || {}).answer || {};
  const previewOf = (card) => {
    const a = answerOf(card.dataset.tag);
    const pick = (a.copy && $('template[data-preview="copy"]', card)) || (a.choice && $(`template[data-preview="${CSS.escape(a.choice)}"]`, card));
    if (!pick) return null;
    const frag = pick.content.cloneNode(true);
    $$("[data-slot]", frag).forEach((slot) => { slot.textContent = a.copy || ""; });
    return frag;
  };

  function paint() {
    $$(".q[data-tag]").forEach((card) => {
      const tag = card.dataset.tag;
      const q = A.questions[tag] || {};
      const local = !!st.answers[tag];
      const a = answerOf(tag);
      const answered = !!(a.choice || a.copy || a.note || a.why);
      $$(`[data-status-for="${tag}"]`).forEach((chip) => {
        if (q.decided && !local) [chip.className, chip.textContent] = ["k done", "결정됨"];
        else if (answered) [chip.className, chip.textContent] = ["k ans", "답 있음 · 반영 전"];
        else [chip.className, chip.textContent] = ["k pend", chip.dataset.label];
      });
      $$(`tr[data-row-for="${tag}"]`).forEach((row) => row.classList.toggle("ask", !q.decided && !answered));
      const live = $("[data-live]", card);
      if (live) {
        $$(":scope > :not(template)", live).forEach((e) => e.remove());
        const frag = previewOf(card);
        if (frag) {
          const label = document.createElement("div");
          label.className = "ui-kind";
          label.textContent = "미리보기";
          live.append(label, frag);
        }
      }
      $$(`[data-preview-for="${tag}"]`).forEach((box) => {
        const frag = previewOf(card);
        box.hidden = !frag;
        box.replaceChildren();
        if (frag) {
          const b = document.createElement("b");
          b.textContent = q.decided && !local ? "확정 문구" : "답변 문구 (확정 전)";
          box.append(b, frag);
        }
      });
      const badge = $(".q-head .k", card);
      let cls, label;
      if (local) [cls, label] = ["k ans", "입력됨 · 반영 전"];
      else if (q.byUser) [cls, label] = ["k ans", "답 받음 · 반영 전"];
      else if (q.decided) [cls, label] = ["k done", "결정됨"];
      else [cls, label] = ["k pend", "답 대기"];
      badge.className = cls;
      badge.textContent = label;
      card.classList.toggle("open", !q.decided && !local && !q.byUser);
    });
    $$("input[data-check]").forEach((input) => {
      const li = input.closest("li");
      const id = input.dataset.check;
      if (!li.classList.contains("stub")) li.classList.toggle("done", input.checked);
      let badge = $(":scope > .k:not(.srv):not(.stub)", li);
      if (id in st.checks) {
        if (!badge) {
          badge = document.createElement("span");
          $(":scope > label", li).after(badge);
        }
        badge.className = "k ans";
        badge.textContent = st.checks[id] ? "체크함 · 반영 전" : "체크 풂 · 반영 전";
      } else if (badge) badge.remove();
    });
    const n = Object.keys(st.answers).length + Object.keys(st.checks).length;
    savebar.hidden = !hasForms && !n;
    if (savebar.hidden) return;
    const viaCopy = !chromium || saveFailed;
    const how = viaCopy ? "'답 복사'를 누른 뒤 채팅에 '복사했어'라고 알려 주세요" : "채팅에 '답 썼어'라고 알려 주세요";
    const copyBtn = viaCopy ? "<button data-copy>답 복사</button>" : "";
    const head = saveFailed ? "이 브라우저에 저장하지 못했어요" : `이 브라우저에 저장됨 · ${n}건 · ${fmt(st.updatedAt)}`;
    savebar.innerHTML = n
      ? `<span>${head}<br>${how}</span><button class="ghost" data-undo>되돌리기</button>${copyBtn}`
      : `<span>답을 고르면 이 브라우저에 자동으로 저장돼요</span>${copyBtn}`;
    const copyEl = $("[data-copy]", savebar);
    if (copyEl) copyEl.onclick = copy;
    const undo = $("[data-undo]", savebar);
    if (undo) undo.onclick = () => {
      if (!confirm("이 브라우저에 저장된 답과 체크를 지우고 페이지에 쓰인 내용으로 되돌릴까요?")) return;
      store.del(KEY);
      location.reload();
    };
  }

  const block = (label, text) => {
    const lines = String(text).split("\n");
    return [`  ${label}: ${lines[0]}`, ...lines.slice(1).map((l) => `    ${l}`)];
  };

  function copyText() {
    const out = [`[flow 답 · ${A.task} · ${fmt(st.updatedAt || Date.now())} · t=${st.updatedAt || 0}]`, A.title, ""];
    for (const [tag, q] of Object.entries(A.questions)) {
      const local = st.answers[tag];
      if (q.decided && !local) continue;
      const a = local || q.answer || {};
      const state = local ? "입력됨" : q.byUser ? "답 받음" : "답 대기";
      out.push(`${tag} ${q.title} (${state})`);
      const label = (optsOf(q).find((o) => o.value === a.choice) || {}).label;
      out.push(...block("답", label || "답 없음"));
      if (a.copy) out.push(...block("문구", a.copy));
      if (a.why) out.push(...block("이유", a.why));
      if (a.note) out.push(...block("메모", a.note));
      if (a.followUp) out.push(...block("되물음", a.followUp));
      out.push("");
    }
    const checks = Object.entries(st.checks);
    if (checks.length) {
      out.push("체크");
      for (const [id, done] of checks) out.push(`  [${done ? "x" : " "}] ${id} ${(A.checks[id] || {}).title || ""}`);
    }
    return out.join("\n").trim() + "\n";
  }

  async function copy() {
    const ok = await copyPlain(copyText());
    toast(ok ? "복사했어요 · 슬랙에 붙이거나 채팅에 '복사했어'라고 알려 주세요" : "복사하지 못했어요");
  }

  async function copyPlain(text) {
    let ok = false;
    try {
      await navigator.clipboard.writeText(text);
      ok = true;
    } catch (e) {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.append(ta);
      ta.select();
      ok = document.execCommand("copy");
      ta.remove();
    }
    return ok;
  }

  if (hasForms && !chromium && store.get("flow-banner-off") !== "1") {
    const head = $(".page > .head");
    const div = document.createElement("div");
    div.className = "banner";
    div.innerHTML = "<p>이 브라우저에서 쓴 답은 Claude가 자동으로 읽지 못해요. Chrome · Aside에서 열거나, 답을 쓴 뒤 '답 복사'를 눌러 주세요.</p><button>닫기</button>";
    $("button", div).onclick = () => {
      store.set("flow-banner-off", "1");
      div.remove();
    };
    (head || $(".page")).after(div);
  }

  // ------------------------------------------------------------ sticky table headers
  // Other tables keep CSS sticky (page.css). A table that scrolls sideways is its own scroll box, which stops
  // CSS sticky at the viewport, so a fixed copy of its header follows instead.

  const pageEl = $(".page");
  const heads = pageEl ? $$(".tbl-scroll > table", pageEl).filter((t) => t.tHead) : [];
  if (heads.length) {
    const bar = document.createElement("div");
    bar.className = "stickyhead";
    bar.hidden = true;
    pageEl.appendChild(bar);
    let current = null, queued = false;
    const scroller = (t) => t.parentElement;
    const place = () => {
      queued = false;
      const t = heads.find((x) => {
        const r = x.getBoundingClientRect();
        return r.top < 0 && r.bottom > x.tHead.offsetHeight + 24;
      });
      if (!t) { bar.hidden = true; current = null; return; }
      if (current !== t) {
        current = t;
        bar.innerHTML = "";
        const copy = document.createElement("table");
        copy.className = t.className;
        const cg = $("colgroup", t);
        if (cg) copy.appendChild(cg.cloneNode(true));
        copy.appendChild(t.tHead.cloneNode(true));
        bar.appendChild(copy);
      }
      const copy = bar.firstChild, box = scroller(t), br = box.getBoundingClientRect();
      copy.style.width = t.getBoundingClientRect().width + "px";
      const from = $$("th", t.tHead), to = $$("th", copy);
      from.forEach((th, i) => {
        const w = th.getBoundingClientRect().width + "px";
        Object.assign(to[i].style, { width: w, minWidth: w, maxWidth: w });
      });
      bar.style.left = br.left + "px";
      bar.style.width = box.clientWidth + "px";
      copy.style.transform = `translateX(${-box.scrollLeft}px)`;
      bar.hidden = false;
    };
    const queue = () => { if (!queued) { queued = true; requestAnimationFrame(place); } };
    document.addEventListener("scroll", queue, true);
    window.addEventListener("resize", () => { current = null; queue(); });
    queue();
  }

  // ------------------------------------------------------------ search
  // window.FLOW_SEARCH comes from flow-search.js at the docs root, loaded by a plain script tag so it works from disk.

  // On a task page the search covers that task's pages 1–6 only, never other tasks or domains.
  const SCOPE = (document.querySelector("main.page") || {}).dataset ? document.querySelector("main.page").dataset.task || "" : "";
  const INDEX = (window.FLOW_SEARCH || []).filter((e) => !SCOPE || (e.s === SCOPE && e.k !== "작업"));
  if (INDEX.length) {
    const here = document.querySelector('script[src$="flow-search.js"]').getAttribute("src").replace(/flow-search\.js$/, "");
    const VERDICT = { Pass: "done", Fail: "v-fail", Partial: "v-partial", Blocked: "v-blocked", "N/T": "out", "N/A": "to", "결함": "v-fail", "확인 필요": "out", "환경 이슈": "to" };
    const btn = document.createElement("button");
    btn.className = "searchbtn";
    const mac = /Mac|iP(hone|ad)/.test(navigator.platform);
    btn.innerHTML = `${SCOPE ? "이 문서 검색" : "검색"}<kbd>${mac ? "⌘" : "Ctrl+"}F</kbd>`;
    document.body.appendChild(btn);
    const kinds = [...new Set(INDEX.map((e) => e.k))];
    const badges = [...new Set(INDEX.flatMap((e) => e.b))].sort();
    // Inside one task the place filter is the stage (기획 · 질문 · 구현 계획 …); across documents, domain › task.
    const placeOf = (e) => SCOPE ? (e.w.split(" › ")[2] || e.t) : e.w.split(" › ").slice(0, 2).join(" › ");
    const places = [...new Set(INDEX.map(placeOf).filter(Boolean))];
    if (!SCOPE) places.sort();
    const box = document.createElement("div");
    box.className = "search";
    box.hidden = true;
    box.innerHTML = `<div class="box" role="dialog" aria-label="검색">
      <input type="search" placeholder="${SCOPE ? "이 문서의 1–6단계에서 ID · 이름 · 내용으로 검색" : "ID · 이름 · 내용으로 검색"}" autocomplete="off">
      <div class="filters">
        <div class="grp" data-g="mode"><span>찾는 곳</span><button class="chip on" data-v="all">이름 + 내용</button><button class="chip" data-v="name">이름만</button><button class="chip" data-v="text">내용만</button></div>
        <div class="grp" data-g="kind"><span>종류</span>${kinds.map((k) => `<button class="chip" data-v="${esc(k)}">${esc(k)}</button>`).join("")}</div>
        ${badges.length ? `<div class="grp" data-g="badge"><span>판정 · 구분</span>${badges.map((b) => `<button class="chip" data-v="${esc(b)}">${esc(b)}</button>`).join("")}</div>` : ""}
        <div class="grp"><span>${SCOPE ? "단계" : "위치"}</span><select><option value="">전체</option>${places.map((p) => `<option>${esc(p)}</option>`).join("")}</select></div>
      </div>
      <div class="count"></div><ol></ol></div>`;
    document.body.appendChild(box);
    const input = $("input", box), list = $("ol", box), count = $(".count", box), place = $("select", box);
    const state = { mode: "all", kind: new Set(), badge: new Set() };
    let sel = 0;
    const norm = (t) => String(t || "").toLowerCase();
    const mark = (text, words) => {
      const live = words.filter(Boolean).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
      if (!live.length) return esc(text);
      return String(text).split(new RegExp(`(${live.join("|")})`, "gi")).map((part, i) => i % 2 ? `<mark>${esc(part)}</mark>` : esc(part)).join("");
    };
    const snippet = (text, words) => {
      const t = String(text || "");
      const i = words.length ? norm(t).indexOf(words[0]) : -1;
      if (i < 0) return t.slice(0, 140);
      const from = Math.max(0, i - 50);
      return (from ? "…" : "") + t.slice(from, from + 160) + (from + 160 < t.length ? "…" : "");
    };
    const run = () => {
      const words = norm(input.value).split(/\s+/).filter(Boolean);
      const hits = [];
      for (const e of INDEX) {
        if (state.kind.size && !state.kind.has(e.k)) continue;
        if (state.badge.size && !e.b.some((b) => state.badge.has(b))) continue;
        if (place.value && placeOf(e) !== place.value) continue;
        const name = norm(e.t), text = norm(e.x);
        let score = 0, ok = true;
        for (const w of words) {
          const inName = state.mode !== "text" && name.includes(w);
          const inText = state.mode !== "name" && text.includes(w);
          if (!inName && !inText) { ok = false; break; }
          score += inName ? (name.startsWith(w) ? 4 : 2) : 1;
        }
        if (ok && (words.length || state.kind.size || state.badge.size || place.value)) hits.push([score, e]);
      }
      hits.sort((a, b) => b[0] - a[0]);
      const shown = hits.slice(0, 200);
      count.textContent = words.length || state.kind.size || state.badge.size || place.value
        ? `${hits.length}건${hits.length > shown.length ? ` · 앞 ${shown.length}건만 보여요` : ""}` : "검색어를 넣거나 필터를 고르세요";
      sel = 0;
      list.innerHTML = shown.map(([, e], i) => `<li><a href="${esc(here + e.u)}"${i === 0 ? ' class="sel"' : ""}>
        <span class="kind">${esc(e.k)}</span><b>${mark(e.t, words)}</b>${e.b.map((b) => `<span class="k ${VERDICT[b] || "out"}">${esc(b)}</span>`).join("")}
        ${e.w ? `<span class="w">${esc(e.w)}</span>` : ""}${e.x ? `<span class="x">${mark(snippet(e.x, words), words)}</span>` : ""}</a></li>`).join("");
    };
    $$(".grp[data-g] .chip", box).forEach((c) => c.addEventListener("click", () => {
      const g = c.parentElement.dataset.g;
      if (g === "mode") {
        $$(".chip", c.parentElement).forEach((x) => x.classList.toggle("on", x === c));
        state.mode = c.dataset.v;
      } else {
        c.classList.toggle("on");
        state[g].has(c.dataset.v) ? state[g].delete(c.dataset.v) : state[g].add(c.dataset.v);
      }
      run();
      input.focus();
    }));
    place.addEventListener("change", run);
    input.addEventListener("input", run);
    const open = () => { box.hidden = false; input.focus(); input.select(); run(); };
    const close = () => { box.hidden = true; };
    btn.addEventListener("click", open);
    box.addEventListener("click", (e) => { if (e.target === box) close(); });
    list.addEventListener("click", (e) => { if (e.target.closest("a")) close(); });
    document.addEventListener("keydown", (e) => {
      const typing = /input|textarea|select/i.test(e.target.tagName);
      const mod = e.metaKey || e.ctrlKey;
      if ((e.key === "/" && !typing) || (mod && (e.key === "k" || e.key === "f"))) { e.preventDefault(); open(); return; }
      if (box.hidden) return;
      const links = $$("a", list);
      if (e.key === "Escape") close();
      else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (!links.length) return;
        links[sel] && links[sel].classList.remove("sel");
        sel = (sel + (e.key === "ArrowDown" ? 1 : links.length - 1)) % links.length;
        links[sel].classList.add("sel");
        links[sel].scrollIntoView({ block: "nearest" });
      } else if (e.key === "Enter" && e.target === input && links[sel]) { links[sel].click(); }
    });
  }
  paint();
})();
