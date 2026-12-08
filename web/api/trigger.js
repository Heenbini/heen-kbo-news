// '지금 수집' 버튼. GITHUB_TOKEN 환경변수가 있을 때만 GitHub의 수집 작업을 바로 실행시킨다.
import { guarded } from "./_lib.js";

export default guarded(async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ error: "POST만 가능" });
  const tok = process.env.GITHUB_TOKEN;
  const repo = process.env.GITHUB_REPO || "Heenbini/kbo-news-collector";
  if (!tok) return res.status(400).json({ error: "GITHUB_TOKEN 미설정", actions: `https://github.com/${repo}/actions/workflows/collect.yml` });
  const r = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/collect.yml/dispatches`, {
    method: "POST",
    headers: { Authorization: `Bearer ${tok}`, Accept: "application/vnd.github+json", "User-Agent": "kbo-news" },
    body: JSON.stringify({ ref: "main" }),
  });
  if (r.status !== 204) return res.status(502).json({ error: `GitHub 응답 ${r.status}` });
  res.status(200).json({ ok: true });
});
