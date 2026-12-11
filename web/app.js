// 야구 뉴스함 화면 동작. 외부 기사 제목은 모두 textContent로만 넣는다(HTML로 해석하지 않음).
const STATUSES = ["미확인", "확인 완료", "포스팅 후보", "작성 예정", "작성 중", "발행 완료", "포스팅 제외"];
const TEAM_COLORS = {
  한화: "#ff6600", LG: "#c30452", KT: "#1d1d1b", 삼성: "#074ca1", 두산: "#131230",
  SSG: "#ce0e2d", 롯데: "#041e42", NC: "#315288", KIA: "#ea0029", 키움: "#820024", 국가대표: "#0f3d91",
};
const TEAMS = ["한화", "LG", "KT", "삼성", "두산", "SSG", "롯데", "NC", "KIA", "키움"];
const TEAM_LOGOS = {
  한화: "hanwha", LG: "lg", KT: "kt", 삼성: "samsung", 두산: "doosan",
  SSG: "ssg", 롯데: "lotte", NC: "nc", KIA: "kia", 키움: "kiwoom",
};
function logo(team, cls = "lg") {
  if (!TEAM_LOGOS[team]) return null;
  const img = el("img", cls);
  img.src = `/logos/${TEAM_LOGOS[team]}.png`;
  img.alt = ""; img.loading = "lazy"; img.decoding = "async";
  return img;
}
const $ = (s) => document.querySelector(s);
const state = { tab: "today", team: "", seg: "todo", offset: 0, data: { articles: [], issues: {} } };
// 화면에 보이는 상태 이름 (저장 값은 그대로)
const LABEL = { "미확인": "상태: 새 기사", "포스팅 후보": "포스팅 추천" };
const TODO = ["포스팅 후보", "작성 예정", "작성 중"];

// ------------------------------------------------------------------ 도우미
async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch {}
  try {  // 클립보드 권한이 없는 브라우저용
    const t = document.createElement("textarea");
    t.value = text; t.setAttribute("readonly", ""); t.style.position = "fixed"; t.style.opacity = "0";
    document.body.append(t); t.select(); const ok = document.execCommand("copy"); t.remove(); return ok;
  } catch { return false; }
}
const todayKST = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
function fmt(ts) {
  if (!ts) return "";
  const d = new Date(ts);
  const diff = (Date.now() - d) / 60000;
  if (diff < 1) return "방금";
  if (diff < 60) return `${Math.floor(diff)}분 전`;
  if (diff < 24 * 60) return `${Math.floor(diff / 60)}시간 전`;
  return d.toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
}
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}
const safeHref = (u) => (/^https?:\/\//i.test(u || "") ? u : "#");
const teamColor = (teams) => TEAM_COLORS[(teams || []).find((t) => TEAM_COLORS[t] && t !== "국가대표") || (teams || [])[0]] || "";

async function api(path, opts = {}) {
  const r = await fetch(path, {
    method: opts.method || "GET",
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
    credentials: "same-origin",
    keepalive: !!opts.keepalive,
  });
  if (r.status === 401) { showLogin(); throw new Error("login"); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(j.error || `오류 ${r.status}`), { data: j });
  return j;
}
let toastTimer;
function toast(msg) {
  let t = $("#toast");
  if (!t) { t = el("div"); t.id = "toast"; document.body.append(t); }
  t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => (t.hidden = true), 2200);
}
const alertErr = (e) => { if (e.message !== "login") toast(`실패: ${e.message}`); };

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

// ------------------------------------------------------------------ 탭/필터
function params() {
  const p = new URLSearchParams();
  const t = state.tab;
  const q = $("#q").value.trim();
  if (q) p.set("q", q);
  if (t === "today") p.set("date", todayKST());
  if (t === "hanwha") { p.set("team", "한화"); p.set("days", "7"); }
  if (t === "important") { p.set("important", "1"); p.set("days", "7"); }
  if (t === "kbo") { if (state.team) p.set("team", state.team); p.set("days", state.team ? "7" : "2"); }
  if (t === "national") { p.set("team", "국가대표"); p.set("days", "30"); }
  if (t === "overseas") { p.set("team", "해외"); p.set("days", "7"); }
  // MLB·NPB 소식(국내 구단 언급 없는 것)은 해외 탭에서만 보이게
  if (["today", "hanwha", "important", "kbo", "national"].includes(t)) p.set("nooverseas", "1");
  if (t === "source") { p.set("source", $("#source").value); p.set("days", "7"); }
  if (t === "date") p.set("date", $("#date").value || todayKST());
  if (t === "fav") p.set("fav", "1");
  if (t === "posting") p.set("posting", state.seg);
  if (q && !["today", "date"].includes(t)) p.set("days", "60");
  if ($("#unread").checked) p.set("unread", "1");
  if ($("#nophoto").checked) p.set("nophoto", "1");
  p.set("sort", $("#sort").value);
  p.set("offset", state.offset);
  return p;
}

function syncFilterVisibility() {
  const t = state.tab;
  $("#teamChips").hidden = t !== "kbo";
  $("#source").hidden = t !== "source";
  $("#date").hidden = t !== "date";
  $("#postSeg").hidden = t !== "posting";
  $("#impHelp").hidden = t !== "important";
  const isStatus = t === "status";
  $("#filters").hidden = isStatus; $("#bulkBar").hidden = isStatus; $("#list").hidden = isStatus;
  $("#moreBtn").hidden = true; $("#statusView").hidden = !isStatus;
}

function buildTeamChips() {
  const box = $("#teamChips");
  const mk = (label, value) => {
    const b = el("button", value === state.team ? "on" : "");
    const img = value && logo(value, "lg-chip");
    if (img) { b.classList.add("has-logo"); b.append(img); }
    b.append(document.createTextNode(label));
    b.addEventListener("click", () => { state.team = value; state.offset = 0; buildTeamChips(); load(); });
    return b;
  };
  box.replaceChildren(mk("전체 구단", ""), ...TEAMS.map((t) => mk(t, t)));
}

document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x === b));
  b.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" });
  state.tab = b.dataset.tab; state.offset = 0; picked.clear();
  syncFilterVisibility();
  state.tab === "status" ? loadStatus() : load();
}));
let qTimer;
$("#q").addEventListener("input", () => { clearTimeout(qTimer); qTimer = setTimeout(() => { state.offset = 0; load(); }, 350); });
["#source", "#date", "#sort", "#unread", "#nophoto"].forEach((s) =>
  $(s).addEventListener("change", () => { state.offset = 0; load(); }));
$("#grouped").addEventListener("change", render);
$("#moreBtn").addEventListener("click", () => { state.offset += 150; load(true); });
$("#refreshBtn").addEventListener("click", () => { loadHeader(); state.tab === "status" ? loadStatus() : load(); });

// ------------------------------------------------------------------ 목록
async function load(append = false) {
  if (!append) { $("#list").replaceChildren(el("p", "empty", "불러오는 중…")); picked.clear(); refreshPicks(); }
  try {
    const d = await api(`/api/articles?${params()}`);
    if (append) { state.data.articles.push(...d.articles); Object.assign(state.data.issues, d.issues); }
    else state.data = d;
    $("#moreBtn").hidden = !d.hasMore;
    render();
  } catch (e) {
    if (e.message !== "login") $("#list").replaceChildren(el("p", "empty", `불러오기 실패: ${e.message}`));
  }
}

function badges(a, extraFirst) {
  const box = el("div", "badges");
  if (extraFirst) box.append(extraFirst);
  if (a.importance === 2) {
    const why = (a.important_tags || []).filter((t) => t !== "한화이글스")[0];
    box.append(el("span", "b imp", why ? `중요 · ${why}` : "중요"));
  } else if (a.importance === 1) box.append(el("span", "b watch", "한화 관심"));
  if (a.nature && a.nature !== "일반") box.append(el("span", `b nat-${a.nature}`, a.nature));
  for (const t of a.teams || []) {
    const s = el("span", "b team");
    const img = logo(t);
    if (img) { s.classList.add("has-logo"); s.append(img); }
    else s.style.setProperty("--c", TEAM_COLORS[t] || "#666");
    s.append(document.createTextNode(t));
    box.append(s);
  }
  if (a.category && !["기타", "FA·계약", "국가대표", "해외야구"].includes(a.category)) box.append(el("span", "b", a.category));
  return box;
}

function statusSelect(current, onChange) {
  const sel = el("select");
  for (const s of STATUSES) sel.append(new Option(LABEL[s] || s, s, false, s === current));
  sel.classList.toggle("set", !["미확인", "확인 완료"].includes(current));
  sel.addEventListener("change", () => { sel.classList.toggle("set", !["미확인", "확인 완료"].includes(sel.value)); onChange(sel.value); });
  return sel;
}

// 포스팅 탭에서만: 추천 ↔ 발행 완료 바로 옮기기
function moveButton(kind, obj, node) {
  if (state.tab !== "posting") return null;
  const toDone = state.seg === "todo";
  const b = el("button", "move", toDone ? "완료 ▸" : "◂ 추천");
  b.title = toDone ? "발행 완료로 옮기기" : "포스팅 추천으로 되돌리기";
  b.addEventListener("click", async (e) => {
    e.stopPropagation();
    const status = toDone ? "발행 완료" : "포스팅 후보";
    try {
      await api("/api/update", { method: "POST", body: { kind, id: obj.id, post_status: status } });
      obj.post_status = status;
      if (kind === "issue") state.data.articles.filter((x) => x.issue_id === obj.id).forEach((x) => (x.post_status = status));
      node.classList.add("leaving");
      setTimeout(() => { node.remove(); updateCount(); }, 250);
      toast(toDone ? "발행 완료로 옮겼어요. '발행 완료'에서 블로그 글 주소를 넣을 수 있어요." : "포스팅 추천으로 되돌렸어요");
    } catch (err) { alertErr(err); }
  });
  return b;
}

function blogRow(kind, obj) {
  const row = el("div", "blog");
  const inp = el("input"); inp.type = "url"; inp.placeholder = "발행한 블로그 글 주소"; inp.value = obj.blog_url || "";
  const save = el("button", "", "저장");
  save.addEventListener("click", async () => {
    try { await api("/api/update", { method: "POST", body: { kind, id: obj.id, blog_url: inp.value.trim() } }); obj.blog_url = inp.value.trim(); toast("저장했어요"); }
    catch (e) { alertErr(e); }
  });
  row.append(inp, save);
  row.hidden = obj.post_status !== "발행 완료";
  return row;
}

function articleCard(a, { issue = null, compact = false } = {}) {
  const card = el("article", "card");
  card.dataset.id = a.id;
  if (!compact) { const c = teamColor(a.teams); if (c) card.style.setProperty("--tc", c); }
  if (a.post_status !== "미확인") card.classList.add("read");
  card.append(el("span", "dot"));
  const follow = issue && issue.post_status === "발행 완료" && a.post_status === "미확인" ? el("span", "b new", "후속") : null;
  if (!compact) card.append(badges(a, follow));
  else if (follow) card.append(badges({}, follow));

  const link = el("a", "title", a.title);
  link.href = safeHref(a.url); link.target = "_blank"; link.rel = "noopener noreferrer";
  link.addEventListener("click", () => markRead([a]));
  card.append(link);

  const meta = el("div", "meta");
  meta.append(el("span", "src", a.source));
  if (a.author) meta.append(el("span", "", a.author));
  meta.append(el("span", "", a.published_at ? fmt(a.published_at) : `${fmt(a.first_seen_at)} 수집`));
  card.append(meta);

  const foot = el("div", "foot");
  const blog = blogRow("article", a);
  foot.append(pickButton(card, `a:${a.id}`));
  foot.append(statusSelect(a.post_status, (v) => setStatus("article", a, v, card, blog)));
  if (!issue) { const mv = moveButton("article", a, card); if (mv) foot.append(mv); }
  const star = el("button", `star${a.is_favorite ? " on" : ""}`, a.is_favorite ? "★" : "☆");
  star.title = "즐겨찾기";
  star.addEventListener("click", async () => {
    a.is_favorite = !a.is_favorite;
    star.textContent = a.is_favorite ? "★" : "☆"; star.classList.toggle("on", a.is_favorite);
    await api("/api/update", { method: "POST", body: { kind: "article", id: a.id, is_favorite: a.is_favorite } }).catch(alertErr);
  });
  const copy = el("button", "copy", "링크");
  copy.title = "기사 주소 복사";
  copy.addEventListener("click", async () => {
    const ok = await copyText(a.url);
    toast(ok ? "링크를 복사했어요" : "복사하지 못했어요. 제목을 길게 눌러 복사해 주세요.");
    if (ok) { copy.textContent = "복사됨"; setTimeout(() => (copy.textContent = "링크"), 1500); }
  });
  foot.append(copy, star);
  card.append(foot, blog);
  tapToPick(card, `a:${a.id}`);
  return card;
}

async function setStatus(kind, obj, status, node, blog) {
  try {
    await api("/api/update", { method: "POST", body: { kind, id: obj.id, post_status: status } });
    obj.post_status = status;
    if (node) node.classList.toggle("read", status !== "미확인");
    if (blog) blog.hidden = status !== "발행 완료";
    if (kind === "issue") state.data.articles.filter((x) => x.issue_id === obj.id).forEach((x) => (x.post_status = status));
    toast(`'${LABEL[status] || status}'(으)로 바꿨어요`);
    updateCount();
  } catch (e) { alertErr(e); }
}

function issueBlock(issue, members) {
  const box = el("section", "issue");
  const lead = members.find((m) => m.importance === 2) || members[0];
  const c = teamColor(lead.teams); if (c) box.style.setProperty("--tc", c);
  const hasFollow = issue.post_status === "발행 완료" && members.some((m) => m.post_status === "미확인");
  box.append(badges({ ...lead, nature: members.some((m) => m.nature === "공식발표") ? "공식발표" : lead.nature },
    hasFollow ? el("span", "b new", "후속 기사") : null));
  const h = el("h3", "", issue.title);
  h.append(el("span", "count", `· ${issue.sources}개 언론사`));
  box.append(h);
  const meta = el("div", "meta");
  meta.append(el("span", "", `최근 ${fmt(members[0].published_at || members[0].first_seen_at)}`));
  box.append(meta);

  const foot = el("div", "foot");
  const blog = blogRow("issue", issue);
  foot.append(pickButton(box, `i:${issue.id}`));
  foot.append(statusSelect(issue.post_status, (v) => setStatus("issue", issue, v, null, blog)));
  const mv = moveButton("issue", issue, box); if (mv) foot.append(mv);
  const tog = el("button", "toggle", `▸ 기사 ${issue.count}건`);
  foot.append(tog);
  box.append(foot, blog);

  const list = el("div", "members"); list.hidden = true;
  tog.addEventListener("click", async () => {
    if (list.hidden && !list.dataset.full) {
      const d = await api(`/api/articles?issue=${issue.id}&sort=latest&limit=200`).catch(() => null);
      const all = d ? d.articles : members;
      list.replaceChildren(...all.map((m) => articleCard(m, { issue, compact: true })));
      list.dataset.full = "1";
    }
    list.hidden = !list.hidden;
    tog.textContent = list.hidden ? `▸ 기사 ${issue.count}건` : "▾ 접기";
  });
  box.append(list);
  tapToPick(box, `i:${issue.id}`);
  box.dataset.members = members.map((m) => m.id).join(",");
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
  $("#list").replaceChildren(...(out.length ? out : [el("p", "empty", "조건에 맞는 기사가 없어요.")]));
  state.groupCount = seen.size;
  updateCount();
  refreshPicks();
}

function updateCount() {
  const arts = state.data.articles;
  const fresh = arts.filter((a) => a.post_status === "미확인").length;
  $("#count").textContent = `기사 ${arts.length}건${$("#grouped").checked && state.groupCount ? ` · 이슈 ${state.groupCount}개` : ""} · 새 기사 ${fresh}건`;
}

// ------------------------------------------------------------------ 골라서 읽음 표시
// 카드의 동그라미(또는 카드 빈 곳)를 눌러 고른 뒤, 아래 막대에서 '읽음 표시'를 누른다.
// 화면을 내리기만 해서는 아무것도 바뀌지 않는다. 제목을 눌러 원문을 연 기사만 바로 읽음이 된다.
const picked = new Set();

function pickButton(node, key) {
  const b = el("button", "pick");
  b.type = "button"; b.title = "선택"; b.setAttribute("aria-label", "선택");
  b.addEventListener("click", (e) => { e.stopPropagation(); togglePick(key); });
  node.dataset.pick = key;
  return b;
}
function tapToPick(node, key) {
  node.addEventListener("click", (e) => {
    if (e.target.closest("a, button, select, input, .members")) return;
    if (getSelection && String(getSelection())) return;   // 글자를 드래그해 복사할 때는 무시
    togglePick(key);
  });
}
function togglePick(key) {
  picked.has(key) ? picked.delete(key) : picked.add(key);
  refreshPicks();
}
function refreshPicks() {
  document.querySelectorAll("[data-pick]").forEach((n) => {
    const on = picked.has(n.dataset.pick);
    n.classList.toggle("picked", on);
    const b = n.querySelector(":scope > .foot > .pick"); if (b) b.setAttribute("aria-pressed", on ? "true" : "false");
  });
  const bar = $("#pickBar");
  bar.hidden = !picked.size;
  document.body.classList.toggle("picking", picked.size > 0);
  $("#pickCount").textContent = `${picked.size}개 선택`;
}

// 고른 것 → 기사 목록 (이슈는 묶인 기사 전체를 서버에서 받아 온다)
async function pickedArticles() {
  const byId = new Map(state.data.articles.map((a) => [String(a.id), a]));
  const out = new Map();
  for (const key of picked) {
    const [k, id] = key.split(":");
    if (k === "a") { const a = byId.get(id); if (a) out.set(id, a); }
    else {
      const d = await api(`/api/articles?issue=${id}&sort=latest&limit=200`);
      for (const a of d.articles) out.set(String(a.id), byId.get(String(a.id)) || a);
    }
  }
  return [...out.values()];
}

function paint(a) {
  document.querySelectorAll(`.card[data-id="${a.id}"]`).forEach((n) => {
    n.classList.toggle("read", a.post_status !== "미확인");
    const s = n.querySelector(".foot select"); if (s) { s.value = a.post_status; s.classList.toggle("set", a.post_status !== "미확인" && a.post_status !== "확인 완료"); }
  });
}

async function applyPicked(toRead) {
  try {
    const arts = (await pickedArticles()).filter((a) => toRead ? a.post_status === "미확인" : a.post_status === "확인 완료");
    if (!arts.length) { toast(toRead ? "고른 것 중 새 기사가 없어요" : "고른 것 중 '확인 완료' 기사가 없어요"); return; }
    const status = toRead ? "확인 완료" : "미확인";
    const ids = arts.map((a) => a.id);
    for (let i = 0; i < ids.length; i += 400)
      await api("/api/update", { method: "POST", body: { kind: "article", ids: ids.slice(i, i + 400), post_status: status, only_status: toRead ? "미확인" : "확인 완료" } });
    arts.forEach((a) => { a.post_status = status; paint(a); });
    picked.clear(); refreshPicks(); updateCount();
    toast(toRead ? `${arts.length}건을 읽음으로 표시했어요` : `${arts.length}건을 새 기사로 되돌렸어요`);
  } catch (e) { alertErr(e); }
}
$("#pickRead").addEventListener("click", () => applyPicked(true));
$("#pickUnread").addEventListener("click", () => { closeMenu(); applyPicked(false); });
$("#pickClear").addEventListener("click", () => { closeMenu(); picked.clear(); refreshPicks(); });
const closeMenu = () => { $("#pickMenu").hidden = true; };
$("#pickMore").addEventListener("click", (e) => { e.stopPropagation(); $("#pickMenu").hidden = !$("#pickMenu").hidden; });
document.addEventListener("click", (e) => { if (!e.target.closest("#pickMenu")) closeMenu(); });

// 숨기기 / 관련 없음 신고 — 목록에서 빠지고, 주소는 남겨 두어 같은 기사가 다시 수집되지 않는다
async function hidePicked(status) {
  closeMenu();
  try {
    const arts = await pickedArticles();
    if (!arts.length) return;
    const msg = status === "관련 없음"
      ? `${arts.length}건을 '관련 없음'으로 신고할까요?\n목록에서 빠지고, 신고 내용은 거르기 규칙을 고칠 때 참고해요.`
      : `${arts.length}건을 숨길까요? (수집 상태 탭 아래에서 되돌릴 수 있어요)`;
    if (!confirm(msg)) return;
    const ids = arts.map((a) => a.id);
    for (let i = 0; i < ids.length; i += 400)
      await api("/api/update", { method: "POST", body: { kind: "article", ids: ids.slice(i, i + 400), post_status: status } });
    const gone = new Set(ids.map(String));
    state.data.articles = state.data.articles.filter((a) => !gone.has(String(a.id)));
    picked.clear();
    render();
    toast(status === "관련 없음" ? `${ids.length}건을 신고했어요` : `${ids.length}건을 숨겼어요`);
  } catch (e) { alertErr(e); }
}
$("#pickHide").addEventListener("click", () => hidePicked("숨김"));
$("#pickLinks").addEventListener("click", async () => {
  closeMenu();
  try {
    const arts = await pickedArticles();
    const text = arts.map((a) => `- ${a.title} (${a.source})\n  ${a.url}`).join("\n");
    toast((await copyText(text)) ? `${arts.length}건의 제목과 링크를 복사했어요` : "복사하지 못했어요");
  } catch (e) { alertErr(e); }
});
document.querySelectorAll("#postSeg button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#postSeg button").forEach((x) => x.classList.toggle("on", x === b));
  state.seg = b.dataset.seg; state.offset = 0; load();
}));
$("#pickReport").addEventListener("click", () => hidePicked("관련 없음"));

// 제목을 눌러 원문을 열면 그 기사만 읽음
function markRead(arts) {
  const fresh = arts.filter((a) => a.post_status === "미확인");
  if (!fresh.length) return;
  fresh.forEach((a) => { a.post_status = "확인 완료"; paint(a); });
  updateCount();
  api("/api/update", { method: "POST", keepalive: true, body: { kind: "article", ids: fresh.map((a) => a.id), post_status: "확인 완료", only_status: "미확인" } })
    .catch(alertErr);
}

$("#markAll").addEventListener("click", async () => {
  const arts = state.data.articles.filter((a) => a.post_status === "미확인");
  if (!arts.length) return toast("새 기사가 없어요");
  if (!confirm(`보이는 새 기사 ${arts.length}건을 모두 '확인 완료'로 바꿀까요?`)) return;
  markRead(arts);
  toast("모두 확인했어요");
});

// ------------------------------------------------------------------ 수집 상태
async function loadHeader() {
  try {
    const s = await api("/api/status");
    $("#lastRun").textContent = s.lastRun ? `마지막 수집 ${fmt(s.lastRun)} · 24시간 신규 ${s.new24h}건` : "아직 수집 기록 없음";
    $("#warnBadge").hidden = !s.warnings;
    $("#warnBadge").textContent = `경고 ${s.warnings}`;
    const cur = $("#source").value;
    $("#source").replaceChildren(...s.sources.map(([name, n]) => new Option(`${name} (${n})`, name)));
    if (cur) $("#source").value = cur;
    return s;
  } catch { return null; }
}
$("#warnBadge").addEventListener("click", () => document.querySelector('#tabs [data-tab="status"]').click());

const healthClass = (h) => (h === "정상" ? "h-정상" : h.startsWith("경고") ? "h-bad" : "h-warn");

async function loadStatus() {
  const v = $("#statusView");
  v.replaceChildren(el("p", "empty", "불러오는 중…"));
  const s = await loadHeader();
  if (!s) { v.replaceChildren(el("p", "empty", "상태를 불러오지 못했어요")); return; }
  const sum = el("div", "sumrow");
  const box = (label, value) => { const d = el("div", "sum"); d.append(el("b", "", value), el("span", "", label)); return d; };
  sum.append(box("마지막 수집", s.lastRun ? fmt(s.lastRun) : "-"), box("24시간 새 기사", String(s.new24h)), box("경고 채널", String(s.warnings)));
  const list = el("div", "chlist");
  for (const c of s.channels.filter((x) => x.enabled)) {
    const row = el("div", "ch");
    row.append(el("span", "nm", c.name), el("span", `hl ${healthClass(c.health)}`, c.health));
    row.append(el("span", "dt",
      `마지막 수집 ${fmt(c.last_run_at) || "-"} · 마지막 정상 ${fmt(c.last_success_at) || "-"} · 최근 신규 ${c.last_new_count ?? 0}건 · 누적 ${c.total_articles}건`
      + (c.consecutive_failures ? ` · 연속 실패 ${c.consecutive_failures}회` : "") + (c.last_retried ? " · 재시도함" : "")));
    if (c.last_error) row.append(el("span", "er", `오류: ${c.last_error}`));
    list.append(row);
  }
  const note = el("p", "muted", "‘주의: 24시간 신규 없음’은 그 채널에 새 기사가 없었다는 뜻이고, ‘경고’는 접속이나 수집 자체가 실패하고 있다는 뜻이에요. 비시즌에는 ‘주의’가 늘 수 있어요.");
  note.style.fontSize = "13px";
  v.replaceChildren(el("h2", "", "수집 상태"), sum, list, note);
  loadHiddenList(v);
}

// 숨긴 기사·신고한 기사 목록 (되돌리기 가능)
async function loadHiddenList(v) {
  const d = await api("/api/articles?hidden=1&sort=latest&limit=100").catch(() => null);
  if (!d) return;
  const box = el("div", "hidlist");
  box.append(el("h3", "", `숨긴 기사 · 신고한 기사 (${d.articles.length}${d.hasMore ? "+" : ""})`));
  if (!d.articles.length) box.append(el("p", "muted", "없어요."));
  for (const a of d.articles) {
    const row = el("div", "hid");
    const link = el("a", "", a.title); link.href = safeHref(a.url); link.target = "_blank"; link.rel = "noopener noreferrer";
    const tag = el("span", `b ${a.post_status === "관련 없음" ? "rep" : ""}`, a.post_status === "관련 없음" ? "신고함" : "숨김");
    const back = el("button", "link", "되돌리기");
    back.addEventListener("click", async () => {
      try {
        await api("/api/update", { method: "POST", body: { kind: "article", id: a.id, post_status: "미확인" } });
        row.remove(); toast("목록으로 되돌렸어요");
      } catch (e) { alertErr(e); }
    });
    const meta = el("div", "meta"); meta.append(tag, el("span", "src", a.source), back);
    row.append(link, meta);
    box.append(row);
  }
  v.append(box);
}

// '지금 수집' — 누르면 버튼이 '수집 중'으로 바뀌고, 새 수집 기록이 들어오면 목록을 자동으로 새로 불러온다.
let collecting = false;
function setCollectBtn(mode) {
  const b = $("#collectBtn");
  b.classList.toggle("busy", mode !== "idle");
  b.disabled = mode !== "idle";
  b.textContent = { idle: "지금 수집", sending: "요청 중…", running: "수집 중…" }[mode];
}
$("#collectBtn").addEventListener("click", async () => {
  if (collecting) return;
  collecting = true; setCollectBtn("sending");
  const startedAt = Date.now();
  try {
    await api("/api/trigger", { method: "POST" });
    setCollectBtn("running");
    toast("수집을 시작했어요. 끝나면 목록이 자동으로 새로고침돼요 (보통 3~5분).");
    let seenNew = 0;
    const poll = setInterval(async () => {
      const s = await api("/api/status").catch(() => null);
      const fresh = s && s.lastRun && new Date(s.lastRun).getTime() > startedAt;
      if (fresh) seenNew += 1;
      // 새 기록이 처음 보인 뒤 한 번 더 기다렸다가(채널들이 차례로 끝나므로) 마무리
      if (seenNew >= 3 || Date.now() - startedAt > 10 * 60e3) {
        clearInterval(poll); collecting = false; setCollectBtn("idle");
        if (fresh) {
          loadHeader(); state.tab === "status" ? loadStatus() : load();
          toast("수집이 끝났어요. 목록을 새로 불러왔어요.");
        } else toast("수집 결과가 아직 안 보여요. 잠시 뒤 새로고침해 주세요.");
      }
    }, 20000);
  } catch (e) {
    collecting = false; setCollectBtn("idle");
    if (e.data?.actions) { if (confirm("버튼 연결이 아직 안 돼 있어요. GitHub에서 직접 실행할까요?")) window.open(e.data.actions, "_blank", "noopener"); }
    else alertErr(e);
  }
});

// ------------------------------------------------------------------ 시작
function decorateTabs() {
  const t = document.querySelector('#tabs [data-tab="hanwha"]');
  if (t && !t.querySelector("img")) { t.classList.add("has-logo"); t.prepend(logo("한화", "lg-tab")); }
}

function init() {
  decorateTabs();
  $("#date").value = todayKST();
  buildTeamChips();
  syncFilterVisibility();
  loadHeader();
  load();
}

// 시작: 로그인 확인용 요청을 따로 보내지 않고, 기사 목록과 상단 요약을 동시에 불러온다 (401이면 로그인 화면)
$("#app").hidden = false;
init();
