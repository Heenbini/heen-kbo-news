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


_bundle_cache: dict[str, str] = {}


def _bundle_with_intermediate(url: str) -> str | None:
    """중간 인증서를 빠뜨린 사이트용.

    서버 인증서의 AIA(발급자 주소)에서 중간 인증서를 받아 certifi 기본 목록에
    덧붙인 묶음 파일을 만든다. 검증은 그대로 켜 둔 채 사용한다(검증을 끄지 않음).
    """
    import ssl
    import tempfile

    import certifi
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding
    from cryptography.x509.oid import AuthorityInformationAccessOID, ExtensionOID

    host = urlparse(url).hostname
    if host in _bundle_cache:
        return _bundle_cache[host]
    pem = ssl.get_server_certificate((host, 443))  # 발급자 주소를 읽기 위한 조회일 뿐
    leaf = x509.load_pem_x509_certificate(pem.encode())
    try:
        aia = leaf.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS).value
    except x509.ExtensionNotFound:
        return None
    issuers = [d.access_location.value for d in aia
               if d.access_method == AuthorityInformationAccessOID.CA_ISSUERS]
    extra = []
    for issuer_url in issuers:
        raw = requests.get(issuer_url, timeout=TIMEOUT).content
        try:
            cert = x509.load_der_x509_certificate(raw)
        except ValueError:
            cert = x509.load_pem_x509_certificate(raw)
        extra.append(cert.public_bytes(Encoding.PEM).decode())
    if not extra:
        return None
    tmp = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
    tmp.write(Path(certifi.where()).read_text() + "\n" + "\n".join(extra))
    tmp.close()
    _bundle_cache[host] = tmp.name
    return tmp.name


def fetch(url: str, notes: list[str] | None = None) -> requests.Response:
    last_exc = None
    verify: bool | str = True
    for attempt in range(3):
        try:
            return requests.get(
                url,
                headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"},
                timeout=TIMEOUT,
                allow_redirects=True,
                verify=verify,
            )
        except requests.exceptions.SSLError as exc:
            last_exc = exc
            if verify is True and "CERTIFICATE_VERIFY_FAILED" in str(exc):
                try:
                    bundle = _bundle_with_intermediate(url)
                except Exception as aia_exc:  # noqa: BLE001
                    bundle = None
                    if notes is not None:
                        notes.append(f"중간 인증서 보완 실패: {aia_exc}"[:120])
                if bundle:
                    verify = bundle
                    if notes is not None:
                        notes.append("사이트가 빠뜨린 중간 인증서를 보완해서 접속(검증 유지)")
                    continue
            time.sleep(3)
        except requests.RequestException as exc:
            last_exc = exc
            time.sleep(5)
    raise last_exc  # type: ignore[misc]


DISCOVER_WORDS = re.compile(r"(baseball|kbo|야구|rss)", re.I)


def test_discover(ch: dict, resp: requests.Response) -> dict:
    """첫 화면에서 RSS 주소와 야구 관련 메뉴 링크를 찾아 기록한다."""
    soup = BeautifulSoup(resp.text, "html.parser")
    feeds = [urljoin(resp.url, l["href"]) for l in soup.find_all("link", href=True)
             if "rss" in (l.get("type") or "") or "atom" in (l.get("type") or "")]
    menu: dict[str, str] = {}
    for a in soup.find_all("a", href=True):
        href, text = a["href"], a.get_text(" ", strip=True)
        if href.startswith(("javascript", "#", "mailto")):
            continue
        if DISCOVER_WORDS.search(href) or DISCOVER_WORDS.search(text):
            full = urljoin(resp.url, href)
            if urlparse(full).netloc.endswith(urlparse(resp.url).netloc.replace("www.", "")):
                menu.setdefault(full, text[:30])
    found = list(menu.items())[:15]
    # 검색엔진용 기사 목록(사이트맵) 주소도 robots.txt에서 찾아 둔다
    base = f"{urlparse(resp.url).scheme}://{urlparse(resp.url).netloc}"
    try:
        rt = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=TIMEOUT)
        sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rt.text) if rt.ok else []
    except requests.RequestException:
        sitemaps = []
    feeds += [f"(사이트맵) {s}" for s in sitemaps]
    return {
        "items": len(feeds) + len(found),
        "feeds": feeds,
        "menu_links": [f"{t} → {u}" for u, t in found],
        "samples": feeds[:3] + [f"{t} → {u}" for u, t in found[:3]],
    }


def test_sitemap(ch: dict, resp: requests.Response) -> dict:
    """검색엔진용 기사 목록(사이트맵) 확인. 기사 주소와 발행 시각을 센다."""
    text = resp.text
    if "<sitemapindex" in text:
        subs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
        return {"items": 0, "note": f"사이트맵 묶음 — 하위 {len(subs)}개: " + ", ".join(subs)}
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
    pattern = ch.get("article_pattern")
    if pattern:
        locs = [u for u in locs if re.search(pattern, u)]
    dates = re.findall(r"<(?:news:publication_date|lastmod)>\s*([^<\s]+)\s*<", text)
    out: dict = {"items": len(locs), "samples": locs[:3]}
    parsed = []
    for d in dates:
        try:
            parsed.append(datetime.fromisoformat(d.replace("Z", "+00:00")))
        except ValueError:
            pass
    parsed = [p if p.tzinfo else p.replace(tzinfo=KST) for p in parsed]
    if parsed:
        out["newest"] = max(parsed).astimezone(KST).strftime("%Y-%m-%d %H:%M")
        out["fresh"] = (datetime.now(timezone.utc) - max(parsed)) < timedelta(hours=FRESH_HOURS)
    out["has_titles"] = "<news:title>" in text
    return out


def test_naver(ch: dict) -> dict:
    """네이버 뉴스 검색(NAVER API HUB 공식 API). 키가 없으면 건너뛴다."""
    cid, secret = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
    if not cid or not secret:
        return {"skipped": "네이버 API 키 미설정 — 키를 넣으면 자동으로 테스트됨"}
    # 2026-07-31부터 신규 키는 네이버 클라우드 NAVER API HUB에서 발급
    r = requests.get(
        "https://naverapihub.apigw.ntruss.com/search/v1/news",
        params={"query": ch["query"], "display": 100, "sort": "date", "format": "json"},
        headers={"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": secret},
        timeout=TIMEOUT,
    )
    out: dict = {"http_status": r.status_code}
    if r.status_code != 200:
        out["note"] = r.text[:150]
        return out
    items = r.json().get("items", [])
    out["items"] = len(items)
    if items:
        from email.utils import parsedate_to_datetime
        dates = [parsedate_to_datetime(i["pubDate"]) for i in items if i.get("pubDate")]
        if dates:
            out["newest"] = max(dates).astimezone(KST).strftime("%Y-%m-%d %H:%M")
            out["oldest"] = min(dates).astimezone(KST).strftime("%Y-%m-%d %H:%M")
            out["fresh"] = True
        hosts = {urlparse(i.get("originallink") or i["link"]).netloc for i in items}
        out["note"] = f"언론사 도메인 {len(hosts)}곳, 가장 오래된 결과 {out.get('oldest', '-')}"
        out["samples"] = [re.sub("<.*?>", "", i["title"])[:60] for i in items[:3]]
    return out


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
    if r.get("skipped"):
        return "건너뜀"
    if r.get("type") == "discover":
        if "error" in r or r.get("http_status", 0) >= 400:
            return "탐색 실패"
        return "탐색 완료"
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
    if r.get("type") in ("rss", "sitemap") and r.get("fresh") is False:
        return "가능(오래된 기사만)"
    return "가능"


def run() -> list[dict]:
    cfg = json.loads((ROOT / "channels.json").read_text(encoding="utf-8"))
    results = []
    for ch in cfg["channels"]:
        r: dict = {k: ch.get(k, "") for k in ("id", "group", "name", "type", "url")}
        started = time.time()
        notes: list[str] = []
        try:
            if ch["type"] == "naver_api":
                r.update(test_naver(ch))
                allowed = False  # 아래 일반 접속은 하지 않음
            else:
                allowed, robots_note = robots_allows(ch["url"])
                r["robots"] = robots_note
            if allowed:
                resp = fetch(ch["url"], notes)
                r["http_status"] = resp.status_code
                r["final_url"] = resp.url
                r["bytes"] = len(resp.content)
                if resp.status_code < 400:
                    tester = {"rss": test_rss, "html": test_html, "discover": test_discover, "sitemap": test_sitemap}[ch["type"]]
                    r.update(tester(ch, resp))
            if notes:
                r["note"] = " / ".join(notes + ([r["note"]] if r.get("note") else []))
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
        note = r.get("skipped") or r.get("note") or r.get("error") or ""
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
    disc = [r for r in results if r["type"] == "discover"]
    if disc:
        lines += ["", "## 주소 탐색 결과 (첫 화면에서 찾은 RSS·야구 메뉴)", ""]
        for r in disc:
            lines.append(f"**{r['name']}** ({r['result']})")
            lines += [f"- RSS: {f}" for f in r.get("feeds", [])] or ["- RSS: 없음"]
            lines += [f"- {m}" for m in r.get("menu_links", [])]
            lines.append("")
    lines += ["", "## 기사 제목 샘플 (상위 3개)", ""]
    for r in results:
        if r.get("samples") and r["type"] != "discover":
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
