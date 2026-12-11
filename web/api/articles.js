// 기사 목록 조회. 화면의 탭·필터가 이 주소에 조건을 붙여 부른다.
import { db, guarded, safeText, STATUSES, HIDDEN, NOT_HIDDEN } from "./_lib.js";

const COLS = "id,url,title,source,author,published_at,first_seen_at,teams,category,nature,summary,importance,important_tags,post_status,blog_url,is_favorite,issue_id";

function kstDayRange(dateStr) {
  // 'YYYY-MM-DD' (한국 날짜) → UTC 시작·끝
  const start = new Date(`${dateStr}T00:00:00+09:00`);
  if (isNaN(start)) return null;
  const end = new Date(start.getTime() + 24 * 3600 * 1000);
  return [start.toISOString(), end.toISOString()];
}

export default guarded(async (req, res) => {
  const q = req.query;
  const f = [`select=${COLS}`];

  // 숨김·관련 없음은 기본 목록에서 빼고, hidden=1일 때만 그것들만 보여 준다
  if (q.hidden === "1") f.push(`post_status=in.(${HIDDEN.map(encodeURIComponent).join(",")})`);
  else f.push(NOT_HIDDEN);

  if (q.issue) {
    f.push(`issue_id=eq.${parseInt(q.issue, 10)}`);
  } else if (q.hidden !== "1") {
    if (q.date) {
      const r = kstDayRange(q.date);
      if (r) f.push(`or=(and(published_at.gte.${r[0]},published_at.lt.${r[1]}),and(published_at.is.null,first_seen_at.gte.${r[0]},first_seen_at.lt.${r[1]}))`);
    } else if (q.days) {
      const since = new Date(Date.now() - Math.min(+q.days || 3, 60) * 86400000).toISOString();
      f.push(`first_seen_at=gte.${since}`);
    }
    if (q.team) f.push(`teams=cs.{${safeText(q.team, 10)}}`);
    if (q.source) f.push(`source=eq.${encodeURIComponent(safeText(q.source, 40))}`);
    if (q.important === "1") f.push("importance=eq.2");
    if (q.nooverseas === "1") f.push(`category=neq.${encodeURIComponent("해외야구")}`);
    if (q.nophoto === "1") f.push(`category=neq.${encodeURIComponent("포토")}`);
    if (q.unread === "1") f.push(`post_status=eq.${encodeURIComponent("미확인")}`);
    if (q.fav === "1") f.push("is_favorite=is.true");
    if (q.status && STATUSES.includes(q.status)) f.push(`post_status=eq.${encodeURIComponent(q.status)}`);
    // 포스팅 탭: todo = 추천·진행 중(포스팅 후보·작성 예정·작성 중), done = 발행 완료
    if (q.posting) {
      const st = q.posting === "done" ? ["발행 완료"]
        : q.posting === "todo" ? ["포스팅 후보", "작성 예정", "작성 중"]
        : ["포스팅 후보", "작성 예정", "작성 중", "발행 완료"];
      f.push(`post_status=in.(${st.map(encodeURIComponent).join(",")})`);
    }
    if (q.q) {
      const t = encodeURIComponent(safeText(q.q));
      if (t) f.push(`or=(title.ilike.*${t}*,summary.ilike.*${t}*,author.ilike.*${t}*)`);
    }
  }
  f.push(q.sort === "importance"
    ? "order=importance.desc,published_at.desc.nullslast,first_seen_at.desc"
    : "order=published_at.desc.nullslast,first_seen_at.desc");
  const limit = Math.min(parseInt(q.limit, 10) || 150, 400);
  const offset = parseInt(q.offset, 10) || 0;
  f.push(`limit=${limit}`, `offset=${offset}`);

  // or= 이 두 번 들어가면 안 되므로, 날짜와 검색이 함께 있으면 and=() 로 합친다
  const ors = f.filter((x) => x.startsWith("or="));
  let parts = f.filter((x) => !x.startsWith("or="));
  if (ors.length === 1) parts.push(ors[0]);
  if (ors.length > 1) parts.push(`and=(${ors.map((o) => "or" + o.slice(3)).join(",")})`);

  const articles = await db(`articles?${parts.join("&")}`);

  // 이 목록에 등장한 이슈 정보와 이슈별 전체 기사 수
  const ids = [...new Set(articles.map((a) => a.issue_id).filter(Boolean))];
  let issues = {};
  if (ids.length) {
    const rows = await db(`issues?select=id,title,post_status,blog_url,is_favorite,updated_at&id=in.(${ids.join(",")})`);
    const counts = await db(`articles?select=issue_id,source&issue_id=in.(${ids.join(",")})&${NOT_HIDDEN}`);
    for (const r of rows) issues[r.id] = { ...r, count: 0, sources: new Set() };
    for (const c of counts) if (issues[c.issue_id]) { issues[c.issue_id].count++; issues[c.issue_id].sources.add(c.source); }
    for (const k in issues) issues[k].sources = issues[k].sources.size;
  }
  res.status(200).json({ articles, issues, hasMore: articles.length === limit });
});
