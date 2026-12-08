import { checkPassword, loginCookie } from "./_lib.js";

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method === "DELETE") {
    res.setHeader("Set-Cookie", "kn_auth=; Path=/; Max-Age=0");
    return res.status(200).json({ ok: true });
  }
  if (req.method !== "POST") return res.status(405).json({ error: "POST만 가능" });
  await new Promise((r) => setTimeout(r, 400)); // 무작위 대입 속도 늦추기
  if (!checkPassword(req.body?.password)) return res.status(401).json({ error: "비밀번호가 맞지 않습니다" });
  res.setHeader("Set-Cookie", loginCookie());
  res.status(200).json({ ok: true });
}
