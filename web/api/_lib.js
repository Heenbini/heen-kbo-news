// 서버 함수 공통 도우미: 창고(Supabase) 호출, 비밀번호 잠금 확인
import crypto from "node:crypto";

export const STATUSES = ["미확인", "확인 완료", "포스팅 후보", "작성 예정", "작성 중", "발행 완료", "포스팅 제외"];
// 목록에서 빠지는 상태: 내가 숨긴 기사, '관련 없음'으로 신고한 기사 (주소는 남겨 두어 다시 수집되지 않게 함)
export const HIDDEN = ["숨김", "관련 없음"];
export const ALL_STATUSES = [...STATUSES, ...HIDDEN];
export const NOT_HIDDEN = `post_status=not.in.(${HIDDEN.map(encodeURIComponent).join(",")})`;

function env(name) {
  const v = process.env[name];
  if (!v) throw new Error(`환경변수 ${name} 가 설정되지 않았습니다`);
  return v;
}

export async function db(path, { method = "GET", body, prefer, range } = {}) {
  const key = env("SUPABASE_SERVICE_KEY");
  const headers = { apikey: key, "Content-Type": "application/json" };
  if (!key.startsWith("sb_")) headers.Authorization = `Bearer ${key}`;
  if (prefer) headers.Prefer = prefer;
  if (range) headers.Range = range;
  const r = await fetch(`${env("SUPABASE_URL").replace(/\/$/, "")}/rest/v1/${path}`, {
    method, headers, body: body ? JSON.stringify(body) : undefined,
  });
  const text = await r.text();
  if (!r.ok) throw new Error(`DB ${r.status}: ${text.slice(0, 200)}`);
  return text ? JSON.parse(text) : null;
}

function token() {
  return crypto.createHmac("sha256", env("SITE_PASSWORD")).update("kbo-news-v1").digest("hex");
}

export function checkPassword(pw) {
  const a = Buffer.from(String(pw || ""));
  const b = Buffer.from(env("SITE_PASSWORD"));
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

export function loginCookie() {
  return `kn_auth=${token()}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${60 * 60 * 24 * 90}`;
}

export function isAuthed(req) {
  const m = /(?:^|;\s*)kn_auth=([a-f0-9]+)/.exec(req.headers.cookie || "");
  if (!m) return false;
  const a = Buffer.from(m[1]);
  const b = Buffer.from(token());
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

// 잠금 확인 + 오류를 한국어 JSON으로 돌려주는 감싸개
export function guarded(handler) {
  return async (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    try {
      if (!isAuthed(req)) return res.status(401).json({ error: "로그인이 필요합니다" });
      await handler(req, res);
    } catch (e) {
      res.status(500).json({ error: String(e.message || e) });
    }
  };
}

// 검색어에서 PostgREST 문법을 깨는 문자를 제거
export function safeText(s, max = 50) {
  return String(s || "").replace(/[,()*\\:"']/g, " ").trim().slice(0, max);
}
