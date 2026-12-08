// 상태 바꾸기: 확인 완료 / 포스팅 상태 / 블로그 주소 / 즐겨찾기 (기사 또는 이슈)
import { db, guarded, ALL_STATUSES as STATUSES } from "./_lib.js";

export default guarded(async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ error: "POST만 가능" });
  const { kind, id, ids, post_status, blog_url, is_favorite, only_unread, only_status } = req.body || {};
  const data = { updated_at: new Date().toISOString() };
  if (post_status !== undefined) {
    if (!STATUSES.includes(post_status)) return res.status(400).json({ error: "알 수 없는 상태" });
    data.post_status = post_status;
  }
  if (blog_url !== undefined) {
    if (blog_url && !/^https?:\/\/\S+$/.test(blog_url)) return res.status(400).json({ error: "블로그 주소는 http로 시작해야 합니다" });
    data.blog_url = blog_url || null;
  }
  if (is_favorite !== undefined) data.is_favorite = !!is_favorite;

  const list = (ids || [id]).map((x) => parseInt(x, 10)).filter((x) => x > 0).slice(0, 500);
  if (!list.length) return res.status(400).json({ error: "대상이 없습니다" });
  const table = kind === "issue" ? "issues" : "articles";
  // only_status: 그 상태인 것만 바꿈 — 읽음 표시·되돌리기가 포스팅 후보 같은 다른 상태를 덮어쓰지 않게
  const cond = only_status || (only_unread ? "미확인" : "");
  if (cond && !STATUSES.includes(cond)) return res.status(400).json({ error: "알 수 없는 상태" });
  const extra = cond ? `&post_status=eq.${encodeURIComponent(cond)}` : "";
  await db(`${table}?id=in.(${list.join(",")})${extra}`, { method: "PATCH", body: data, prefer: "return=minimal" });

  // 이슈 상태를 바꾸면 묶인 기사들도 같은 상태로 (이후 들어오는 후속 기사는 '미확인'으로 남아 눈에 띔)
  if (kind === "issue" && data.post_status) {
    await db(`articles?issue_id=in.(${list.join(",")})`, {
      method: "PATCH", body: { post_status: data.post_status, updated_at: data.updated_at }, prefer: "return=minimal",
    });
  }
  res.status(200).json({ ok: true });
});
