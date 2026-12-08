// 수집 상태 모니터링 + 화면 상단 요약
import { db, guarded } from "./_lib.js";

export default guarded(async (req, res) => {
  const channels = await db("channel_status?select=*&enabled=is.true&order=grp.asc,name.asc");
  const since = new Date(Date.now() - 24 * 3600 * 1000).toISOString();
  const recent = await db(`articles?select=source&first_seen_at=gte.${since}`, { range: "0-4999" });
  const sources = {};
  for (const r of recent) sources[r.source] = (sources[r.source] || 0) + 1;
  const lastRun = channels.reduce((m, c) => (c.last_run_at && (!m || c.last_run_at > m) ? c.last_run_at : m), null);
  res.status(200).json({
    channels,
    lastRun,
    new24h: recent.length,
    sources: Object.entries(sources).sort((a, b) => b[1] - a[1]),
    warnings: channels.filter((c) => c.enabled && c.health !== "정상").length,
    canTrigger: !!process.env.GITHUB_TOKEN,
  });
});
