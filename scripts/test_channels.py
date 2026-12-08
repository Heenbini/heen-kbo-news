"""채널별 실제 수집 가능 여부 테스트.

channels.json의 각 채널을 한 번씩 열어 보고 결과를 results/ 폴더에 저장한다.
- robots.txt가 막은 주소는 열지 않고 '사이트 규칙상 차단'으로 기록한다.
- 한 채널이 실패해도 나머지 채널 테스트는 계속한다.
- 기사 본문은 저장하지 않고 제목·링크·시각만 확인한다.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))
UA = "KBONewsCollector/0.1 (+https://github.com/Heenbini/kbo-news-collector)"
TIMEOUT = 20
FRESH_HOURS = 72  # 최신 기사가 이 시간 안이면 '최신 기사 확인'

BASEBALL_WORDS = [
    "야구", "KBO", "이글스", "트윈스", "위즈", "라이온즈", "베어스", "랜더스",
    "자이언츠", "다이노스", "타이거즈", "히어로즈", "한화", "LG", "KT", "삼성",
    "두산", "SSG", "롯데", "NC", "KIA", "키움", "FA", "투수", "타자", "WBSC",
    "APBC", "프리미어12", "대표팀",
]

_robots_cache: dict[str, robotparser.RobotFileParser | None] = {}


def robots_allows(url: str) -> tuple[bool, str]:
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    if base not in _robots_cache:
        rp = robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=TIMEOUT)
            if r.status_code >= 400:
                rp = None  # robots.txt 없음 → 제한 없음으로 간주
            else:
                rp.parse(r.text.splitlines())
        except requests.RequestException:
            rp = None
        _robots_cache[base] = rp
    rp = _robots_cache[base]
    if rp is None:
        return True, "robots.txt 없음/확인불가"
    ok = rp.can_fetch(UA, url)
    return ok, "허용" if ok else "robots.txt에서 차단"


def fetch(url: str) -> requests.Response:
    last_exc = None
    for attempt in range(2):  # 1회 재시도
        try:
            return requests.get(
                url,
                headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"},
                timeout=TIMEOUT,
                allow_redirects=True,
            )
        except requests.RequestException as exc:
            last_exc = exc
            time.sleep(3)
    raise last_exc  # type: ignore[misc]


def is_baseball(text: str) -> bool:
    return any(w in text for w in BASEBALL_WORDS)


def test_rss(ch: dict, resp: requests.Response) -> dict:
    feed = feedparser.parse(resp.content)
    items = feed.entries
    out: dict = {"items": len(items)}
    if not items:
        out["note"] = "피드 형식이 아니거나 비어 있음" + (" (형식 오류)" if feed.bozo else "")
        return out
    dates = []
    for e in items:
        t = e.get("published_parsed") or e.get("updated_parsed")
        if t:
            dates.append(datetime(*t[:6], tzinfo=timezone.utc))
    if dates:
        out["newest"] = max(dates).astimezone(KST).strftime("%Y-%m-%d %H:%M")
        out["oldest"] = min(dates).astimezone(KST).strftime("%Y-%m-%d %H:%M")
        out["fresh"] = (datetime.now(timezone.utc) - max(dates)) < timedelta(hours=FRESH_HOURS)
    out["has_author"] = any(e.get("author") for e in items)
    if not ch.get("baseball_only", False):
        out["baseball_items"] = sum(1 for e in items if is_baseball(e.get("title", "")))
    out["samples"] = [e.get("title", "")[:60] for e in items[:3]]
    return out


def test_html(ch: dict, resp: requests.Response) -> dict:
    soup = BeautifulSoup(resp.text, "html.parser")
    pattern = re.compile(ch.get("article_pattern", "."))
    seen: dict[str, str] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if pattern.search(href):
            full = urljoin(resp.url, href)
            title = a.get_text(" ", strip=True)
            if full not in seen or (title and len(title) > len(seen[full])):
                seen[full] = title
    titled = {u: t for u, t in seen.items() if len(t) >= 8}
    out: dict = {"items": len(titled), "links_matched": len(seen)}
    out["samples"] = [t[:60] for t in list(titled.values())[:3]]
    text_len = len(soup.get_text(" ", strip=True))
    out["page_text_chars"] = text_len
    if not titled:
        out["note"] = (
            "기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음"
        )
    return out


def classify(r: dict) -> str:
    if r.get("robots") == "robots.txt에서 차단":
        return "사이트 규칙상 차단"
    if "error" in r:
        return "접속 실패"
    code = r.get("http_status", 0)
    if code in (401, 403, 429) or code >= 500:
        return "접근 거부" if code < 500 else "서버 오류"
    if code >= 400:
        return "주소 없음"
    if r.get("items", 0) == 0:
        return "내용 없음"
    if r.get("type") == "rss" and r.get("fresh") is False:
        return "가능(오래된 기사만)"
    return "가능"


def run() -> list[dict]:
    cfg = json.loads((ROOT / "channels.json").read_text(encoding="utf-8"))
    results = []
    for ch in cfg["channels"]:
        r: dict = {k: ch[k] for k in ("id", "group", "name", "type", "url")}
        started = time.time()
        try:
            allowed, robots_note = robots_allows(ch["url"])
            r["robots"] = robots_note
            if allowed:
                resp = fetch(ch["url"])
                r["http_status"] = resp.status_code
                r["final_url"] = resp.url
                r["bytes"] = len(resp.content)
                if resp.status_code < 400:
                    r.update(test_rss(ch, resp) if ch["type"] == "rss" else test_html(ch, resp))
        except Exception as exc:  # 한 채널 실패가 전체를 멈추지 않게
            r["error"] = f"{type(exc).__name__}: {exc}"[:200]
            traceback.print_exc()
        r["seconds"] = round(time.time() - started, 1)
        r["result"] = classify(r)
        results.append(r)
        print(f"[{r['result']}] {ch['name']} — {r.get('http_status', '-')} items={r.get('items', '-')}")
        time.sleep(1)  # 사이트 부담 줄이기
    return results


def to_markdown(results: list[dict], ran_at: str) -> str:
    lines = [
        f"# 채널 수집 테스트 결과",
        "",
        f"- 실행 시각: {ran_at} (KST)",
        f"- 실행 위치: GitHub Actions 서버 (실제 자동 수집이 돌아갈 곳)",
        "",
        "| 결과 | 분류 | 채널 | 방식 | HTTP | 기사 수 | 최신 기사 | 비고 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        note = r.get("note") or r.get("error") or ""
        if r.get("robots") == "robots.txt에서 차단":
            note = "robots.txt가 자동 접근을 막음 (열지 않음)"
        if "baseball_items" in r:
            note = f"야구 관련 {r['baseball_items']}건 " + note
        if r.get("has_author"):
            note = "기자명 있음. " + note
        lines.append(
            "| {res} | {grp} | {name} | {typ} | {st} | {it} | {nw} | {nt} |".format(
                res=r["result"], grp=r["group"], name=r["name"], typ=r["type"].upper(),
                st=r.get("http_status", "-"), it=r.get("items", "-"),
                nw=r.get("newest", "-"), nt=note.strip().replace("|", "/"),
            )
        )
    lines += ["", "## 기사 제목 샘플 (상위 3개)", ""]
    for r in results:
        if r.get("samples"):
            lines.append(f"**{r['name']}**")
            lines += [f"- {s}" for s in r["samples"]]
            lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    ran_at = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    results = run()
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "channel_test.json").write_text(
        json.dumps({"ran_at": ran_at, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    md = to_markdown(results, ran_at)
    (out_dir / "channel_test.md").write_text(md, encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
