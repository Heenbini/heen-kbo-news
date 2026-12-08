// 야구 뉴스함 화면 동작. 외부 기사 제목은 모두 textContent로만 넣는다(HTML로 해석하지 않음).
const STATUSES = ["미확인", "확인 완료", "포스팅 후보", "작성 예정", "작성 중", "발행 완료", "포스팅 제외"];
const $ = (s) => document.querySelector(s);
const state = { tab: "today", offset: 0, data: { articles: [], issues: {} }, sources: [] };

function todayKST() {
  return new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
}
function fmt(ts) {
  if (!ts) return "";
  const d = new Date(ts);
  const now = Date.now();
  const diff = (now - d) / 60000;
  if (diff < 60) return `${Math.max(1, Math.round(diff))}분 전`;
  if (diff < 24 * 60) return `${Math.round(diff / 60)}시간 전`;
  return d.toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
}
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function safeHref(u) {
  return /^https?:\/\//i.test(u || "") ? u : "#";
}

async function api(path, opts = {}) {
  const r = await fetch(path, {
    method: opts.method || "GET",
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
    credentials: "same-origin",
  });
  if (r.status === 401) { showLogin(); throw new Error("login"); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(j.error || `오류 ${r.status}`), { data: j });
  return j;
}

// ------------------------------------------------------------------ 로그인
function showLogin() { $("#app").hidden = true; $("#login").hidden = false; $("#pw").focus(); }
$("#loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("#loginErr").textContent = "";
  const r = await fetch("/api/login", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password: $("#pw").value }) });
  if (!r.ok) { $("#loginErr").textContent = (await r.json().catch(() => ({}))).error || "로그인 실패"; return; }
  $("#login").hidden = true; $("#app").hidden = false; init();
});

// ------------------------------------------------------------------ 필터/탭
function params() {
  const p = new URLSearchParams();
  const t = state.tab;
  const q = $("#q").value.trim();
  if (q) p.set("q", q);
  if (t === "today") p.set("date", todayKST());
  if (t === "important") { p.set("important", "1"); p.set("days", "7"); }
  if (t === "team") { p.set("team", $("#team").value); p.set("days", "7"); }
  if (t === "national") { p.set("team", "국가대표"); p.set("days", "30"); }
  if (t === "source") { p.set("source", $("#source").value); p.set("days", "7"); }
  if (t === "date") p.set("date", $("#date").value || todayKST());
  if (t === "fav") p.set("fav", "1");
  if (t === "posting") { const s = $("#statusSel").value; s ? p.set("status", s) : p.set("posting", "1"); }
  if (q && !["today", "date"].includes(t)) p.set("days", "60");
  if ($("#unread").checked) p.set("unread", "1");
  if ($("#nophoto").checked && !p.has("issue")) p.set("nophoto", "1");
  p.set("sort", $("#sort").value);
  p.set("offset", state.offset);
  return p;
}

function syncFilterVisibility() {
  const t = state.tab;
  $("#team").hidden = t !== "team";
  $("#source").hidden = t !== "source";
  $("#date").hidden = t !== "date";
  $("#statusSel").hidden = t !== "posting";
  const isStatus = t === "status";
  $("#filters").hidden = isStatus; $("#bulkBar").hidden = isStatus; $("#list").hidden = isStatus;
  $("#moreBtn").hidden = true; $("#statusView").hidden = !isStatus;
}

document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x === b));
  state.tab = b.dataset.tab; state.offset = 0;
  syncFilterVisibility();
  state.tab === "status" ? loadStatus() : load();
}));
let qTimer;
$("#q").addEventListener("input", () => { clearTimeout(qTimer); qTimer = setTimeout(() => { state.offset = 0; load(); }, 350); });
["#team", "#source", "#date", "#statusSel", "#sort", "#unread", "#grouped", "#nophoto"].forEach((s) =>
  $(s).addEventListener("change", () => { state.offset = 0; s === "#grouped" ? render() : load(); }));
$("#moreBtn").addEventListener("click", () => { state.offset += 150; load(true); });
$("#refreshBtn").addEventListener("click", () => (state.tab === "status" ? loadStatus() : load()));

// ------------------------------------------------------------------ 목록
async function load(append = false) {
  if (!append) $("#list").replaceChildren(el("p", "muted", "불러오는 중…"));
  try {
    const d = await api(`/api/articles?${params()}`);
    if (append) {
      state.data.articles.push(...d.articles);
      Object.assign(state.data.issues, d.issues);
    } else state.data = d;
    $("#moreBtn").hidden = !d.hasMore;
    render();
  } catch (e) {
    if (e.message !== "login") $("#list").replaceChildren(el("p", "err", `불러오기 실패: ${e.message}`));
  }
}

function badgesFor(a) {
  const box = el("div", "badges");
  if (a.importance === 2) box.append(el("span", "b imp", "중요"));
  if (a.nature && a.nature !== "일반") box.append(el("span", `b nat-${a.nature}`, a.nature));
  if (a.category && a.category !== "기타") box.append(el("span", "b", a.category));
  for (const t of a.teams || []) box.append(el("span", `b team-${t}`, t));
  return box;
}

function articleCard(a, { inIssue = false, issue = null } = {}) {
  const node = $("#tplArticle").content.firstElementChild.cloneNode(true);
  if (a.post_status !== "미확인" && state.tab !== "posting") node.classList.add("read");
  const badges = badgesFor(a);
  if (issue && issue.post_status === "발행 완료" && a.post_status === "미확인") badges.prepend(el("span", "b new", "후속"));
  node.querySelector(".badges").replaceWith(badges);
  const link = node.querySelector(".title");
  link.textContent = a.title;
  link.href = safeHref(a.url);
  link.addEventListener("click", () => { if (a.post_status === "미확인") setStatus("article", a, "확인 완료", node, true); });
  const time = a.published_at ? fmt(a.published_at) : `${fmt(a.first_seen_at)} 수집`;
  node.querySelector(".meta").textContent = [a.source, a.author, time].filter(Boolean).join(" · ");

  const sel = node.querySelector(".st");
  for (const s of STATUSES) sel.append(new Option(s, s, false, s === a.post_status));
  sel.addEventListener("change", () => setStatus("article", a, sel.value, node));
  node.querySelector(".ok").addEventListener("click", () => setStatus("article", a, "확인 완료", node));
  const fav = node.querySelector(".fav");
  const paintFav = () => { fav.classList.toggle("on", a.is_favorite); fav.textContent = a.is_favorite ? "★" : "☆"; };
  paintFav();
  fav.addEventListener("click", async () => {
    a.is_favorite = !a.is_favorite; paintFav();
    await api("/api/update", { method: "POST", body: { kind: "article", id: a.id, is_favorite: a.is_favorite } }).catch(alertErr);
  });
  blogBox(node, "article", a);
  if (inIssue) node.querySelector(".ok").hidden = true;
  return node;
}

function blogBox(node, kind, obj) {
  const box = node.querySelector(".blog");
  const input = box.querySelector(".blogUrl");
  input.value = obj.blog_url || "";
  box.hidden = obj.post_status !== "발행 완료";
  box.querySelector(".saveBlog").addEventListener("click", async () => {
    try {
      await api("/api/update", { method: "POST", body: { kind, id: obj.id, blog_url: input.value.trim() } });
      obj.blog_url = input.value.trim(); toast("저장했어요");
    } catch (e) { alertErr(e); }
  });
}

async function setStatus(kind, obj, status, node, silent = false) {
  try {
    await api("/api/update", { method: "POST", body: { kind, id: obj.id, post_status: status } });
    obj.post_status = status;
    if (node) {
      node.classList.toggle("read", status !== "미확인" && state.tab !== "posting");
      const sel = node.querySelector(":scope > .actions .st, :scope > .head .st");
      if (sel) sel.value = status;
      const blog = node.querySelector(":scope > .blog");
      if (blog) blog.hidden = status !== "발행 완료";
    }
    if (kind === "issue") state.data.articles.filter((x) => x.issue_id === obj.id).forEach((x) => (x.post_status = status));
    if (!silent) toast(`'${status}'(으)로 바꿨어요`);
    if (kind === "issue") render();
  } catch (e) { alertErr(e); }
}

function issueBlock(issue, members) {
  const box = el("section", "issue");
  const head = el("div", "head");
  const lead = members.find((m) => m.importance === 2) || members[0];
  head.append(badgesFor({ ...lead, nature: members.some((m) => m.nature === "공식발표") ? "공식발표" : lead.nature }));
  head.append(el("h3", "", issue.title));
  head.append(el("div", "meta", `기사 ${issue.count}건 · 언론사 ${issue.sources}곳 · 최근 ${fmt(members[0].published_at || members[0].first_seen_at)}`));
  const actions = el("div", "actions");
  const sel = el("select", "st");
  for (const s of STATUSES) sel.append(new Option(s, s, false, s === issue.post_status));
  sel.addEventListener("change", () => setStatus("issue", issue, sel.value, box));
  const okBtn = el("button", "", "이슈 확인");
  okBtn.addEventListener("click", () => setStatus("issue", issue, "확인 완료", box));
  const tog = el("button", "toggle", "기사 펼치기");
  actions.append(sel, okBtn, tog);
  head.append(actions);
  box.append(head);

  const blog = el("div", "blog");
  const inp = el("input", "blogUrl"); inp.type = "url"; inp.placeholder = "발행한 블로그 글 주소"; inp.value = issue.blog_url || "";
  const save = el("button", "", "저장");
  save.addEventListener("click", async () => {
    try { await api("/api/update", { method: "POST", body: { kind: "issue", id: issue.id, blog_url: inp.value.trim() } }); issue.blog_url = inp.value.trim(); toast("저장했어요"); }
    catch (e) { alertErr(e); }
  });
  blog.append(inp, save); blog.hidden = issue.post_status !== "발행 완료";
  box.append(blog);

  const list = el("div", "members"); list.hidden = true;
  tog.addEventListener("click", async () => {
    if (list.hidden && !list.dataset.full) {
      // 이 이슈의 전체 기사(지금 필터에 안 걸린 것 포함)를 불러온다
      const d = await api(`/api/articles?issue=${issue.id}&sort=latest&limit=200`).catch(() => null);
      const all = d ? d.articles : members;
      list.replaceChildren(...all.map((m) => articleCard(m, { inIssue: true, issue })));
      list.dataset.full = "1";
    }
    list.hidden = !list.hidden;
    tog.textContent = list.hidden ? "기사 펼치기" : "접기";
  });
  if (members.some((m) => issue.post_status === "발행 완료" && m.post_status === "미확인")) {
    head.querySelector(".badges").prepend(el("span", "b new", "후속 기사 있음"));
  }
  box.append(list);
  return box;
}

function render() {
  const { articles, issues } = state.data;
  const out = [];
  const grouped = $("#grouped").checked;
  const seen = new Set();
  for (const a of articles) {
    if (grouped && a.issue_id && issues[a.issue_id]) {
      if (seen.has(a.issue_id)) continue;
      seen.add(a.issue_id);
      out.push(issueBlock(issues[a.issue_id], articles.filter((x) => x.issue_id === a.issue_id)));
    } else out.push(articleCard(a));
  }
  $("#list").replaceChildren(...(out.length ? out : [el("p", "muted", "조건에 맞는 기사가 없어요.")]));
  const unread = articles.filter((a) => a.post_status === "미확인").length;
  $("#count").textContent = `기사 ${articles.length}건${grouped ? ` (이슈 ${seen.size}개로 묶음)` : ""} · 미확인 ${unread}건`;
}

$("#markAll").addEventListener("click", async () => {
  const ids = state.data.articles.filter((a) => a.post_status === "미확인").map((a) => a.id);
  if (!ids.length) return toast("미확인 기사가 없어요");
  if (!confirm(`보이는 미확인 기사 ${ids.length}건을 '확인 완료'로 바꿀까요?`)) return;
  try {
    for (let i = 0; i < ids.length; i += 400) await api("/api/update", { method: "POST", body: { kind: "article", ids: ids.slice(i, i + 400), post_status: "확인 완료" } });
    state.data.articles.forEach((a) => { if (ids.includes(a.id)) a.post_status = "확인 완료"; });
    render(); toast("모두 확인 완료로 바꿨어요");
  } catch (e) { alertErr(e); }
});

// ------------------------------------------------------------------ 수집 상태
async function loadHeader() {
  try {
    const s = await api("/api/status");
    state.status = s;
    $("#lastRun").textContent = s.lastRun ? `마지막 수집 ${fmt(s.lastRun)} · 24시간 신규 ${s.new24h}건` : "아직 수집 기록 없음";
    $("#warnBadge").hidden = !s.warnings;
    $("#warnBadge").textContent = `수집 경고 ${s.warnings}`;
    const cur = $("#source").value;
    $("#source").replaceChildren(...s.sources.map(([name, n]) => new Option(`${name} (${n})`, name)));
    if (cur) $("#source").value = cur;
    return s;
  } catch { return null; }
}
$("#warnBadge").addEventListener("click", () => document.querySelector('#tabs [data-tab="status"]').click());

function healthClass(h) { return h === "정상" ? "h-정상" : h.startsWith("경고") ? "h-bad" : "h-warn"; }

async function loadStatus() {
  const s = await loadHeader();
  const v = $("#statusView");
  if (!s) { v.replaceChildren(el("p", "err", "상태를 불러오지 못했어요")); return; }
  const sum = el("div", "sumrow");
  const box = (label, value) => { const d = el("div", "sum"); d.append(el("b", "", value), el("span", "muted", label)); return d; };
  sum.append(box("마지막 수집", s.lastRun ? fmt(s.lastRun) : "-"), box("24시간 신규 기사", String(s.new24h)), box("경고 채널", String(s.warnings)));
  const t = el("table", "st");
  const hr = el("tr"); ["채널", "상태", "마지막 수집", "마지막 정상", "최근 신규", "누적", "연속 실패", "재시도", "오류"].forEach((h) => hr.append(el("th", "", h)));
  t.append(hr);
  for (const c of s.channels) {
    const tr = el("tr");
    const cells = [c.name, c.health, fmt(c.last_run_at), fmt(c.last_success_at), c.last_new_count ?? "-", c.total_articles,
      c.consecutive_failures, c.last_retried ? "재시도함" : "", c.last_error || ""];
    cells.forEach((x, i) => { const td = el("td", i === 1 ? healthClass(c.health) : "", String(x ?? "")); tr.append(td); });
    t.append(tr);
  }
  const note = el("p", "muted", "‘주의: 24시간 신규 없음’은 그 채널에 새 기사가 없었다는 뜻이고, ‘경고’는 접속이나 수집 자체가 실패하고 있다는 뜻이에요. 비시즌에는 주의가 늘 수 있어요.");
  v.replaceChildren(el("h2", "", "수집 상태"), sum, t, note);
}

$("#collectBtn").addEventListener("click", async () => {
  try {
    await api("/api/trigger", { method: "POST" });
    toast("수집을 시작했어요. 2~5분 뒤 새로고침해 주세요.");
  } catch (e) {
    if (e.data?.actions) { if (confirm("버튼 연결이 아직 안 돼 있어요. GitHub에서 직접 실행할까요?")) window.open(e.data.actions, "_blank", "noopener"); }
    else alertErr(e);
  }
});

// ------------------------------------------------------------------ 기타
let toastTimer;
function toast(msg) {
  let t = $("#toast");
  if (!t) { t = el("div"); t.id = "toast"; Object.assign(t.style, { position: "fixed", left: "50%", bottom: "24px", transform: "translateX(-50%)", background: "#1d1d1f", color: "#fff", padding: "8px 14px", borderRadius: "8px", fontSize: "14px", zIndex: 20 }); document.body.append(t); }
  t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => (t.hidden = true), 2200);
}
function alertErr(e) { if (e.message !== "login") toast(`실패: ${e.message}`); }

function init() {
  $("#date").value = todayKST();
  $("#statusSel").replaceChildren(new Option("포스팅 진행 중 전체", ""), ...STATUSES.slice(2).map((s) => new Option(s, s)));
  syncFilterVisibility();
  loadHeader();
  load();
}

// 첫 진입: 로그인되어 있는지 확인
fetch("/api/status", { credentials: "same-origin" }).then((r) => {
  if (r.status === 401) showLogin();
  else { $("#app").hidden = false; init(); }
}).catch(showLogin);
