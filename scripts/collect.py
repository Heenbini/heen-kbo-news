"""매시간 실행되는 실제 기사 수집 프로그램.

흐름: 채널마다 목록/RSS 확인 → 야구 기사만 골라 분류 → 창고(Supabase)에 저장(같은 주소는 건너뜀)
→ 새로 들어온 목록형 기사는 기사 페이지의 메타정보에서 발행 시각·기자명 보완 → 채널별 수집 기록 저장.
한 채널이 실패해도 다른 채널은 계속 진행한다. 기사 본문은 저장하지 않는다.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

import feedparser
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import BASEBALL_WORDS, SPORTS_OUTLETS, classify, is_baseball, is_baseball_strict, player_names  # noqa: E402
from test_channels import UA, fetch, robots_allows  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))
TIMEOUT = 20
MAX_DETAIL_FETCH = 30  # 채널당 한 번에 발행시각을 보완할 최대 기사 수

# ---------------------------------------------------------------- 창고(Supabase)


class Store:
    def __init__(self) -> None:
        self.base = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1"
        key = os.environ["SUPABASE_SERVICE_KEY"]
        self.h = {"apikey": key, "Content-Type": "application/json"}
        if not key.startswith("sb_"):  # 예전 형식(JWT) 키는 Authorization 헤더도 필요
            self.h["Authorization"] = f"Bearer {key}"

    def _req(self, method: str, path: str, **kw) -> requests.Response:
        r = requests.request(method, f"{self.base}/{path}", headers={**self.h, **kw.pop("headers", {})},
                             timeout=30, **kw)
        if r.status_code >= 400:
            raise RuntimeError(f"Supabase {method} {path} → {r.status_code}: {r.text[:300]}")
        return r

    def upsert_channels(self, rows: list[dict]) -> None:
        self._req("POST", "channels?on_conflict=id", json=rows,
                  headers={"Prefer": "resolution=merge-duplicates,return=minimal"})

    def insert_articles(self, rows: list[dict]) -> list[dict]:
        """새 주소만 저장하고, 실제로 새로 들어간 줄만 돌려받는다."""
        if not rows:
            return []
        out = []
        for i in range(0, len(rows), 200):
            r = self._req("POST", "articles?on_conflict=url&select=id,url,channel_id,published_at",
                          json=rows[i:i + 200],
                          headers={"Prefer": "resolution=ignore-duplicates,return=representation"})
            out += r.json()
        return out

    def patch_article(self, article_id: int, data: dict) -> None:
        self._req("PATCH", f"articles?id=eq.{article_id}", json=data, headers={"Prefer": "return=minimal"})

    def log_run(self, row: dict) -> None:
        self._req("POST", "channel_runs", json=row, headers={"Prefer": "return=minimal"})


# ---------------------------------------------------------------- 공통 도우미

TRACKING_PARAMS = re.compile(r"^(utm_|fbclid|gclid|from|ref|sns|cmpt|input)", re.I)


def normalize_url(url: str) -> str:
    """같은 기사가 다른 주소로 두 번 저장되지 않게 주소를 정리한다."""
    p = urlparse(url.strip())
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=False) if not TRACKING_PARAMS.match(k)]
    netloc = p.netloc.lower()
    return urlunparse(("https", netloc, p.path.rstrip("/") or "/", "", urlencode(q), ""))


def clean(text: str | None, limit: int = 300) -> str:
    if not text:
        return ""
    text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text[:limit]


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).isoformat() if dt else None


TAIL_DATE = re.compile(r"\s*([가-힣]{2,4}\s?기자\s*[ㆍ·・,]?\s*)?(입력|수정|기사입력)?\s*:?\s*\d{4}[.\-/]\s?\d{1,2}[.\-/]\s?\d{1,2}\.?\s*[・·ㆍ|]?\s*(오전|오후)?\s*\d{1,2}:\d{2}(:\d{2})?\s*$")


def strip_tail_date(title: str) -> str:
    """목록 페이지에서 제목 끝에 붙어 오는 '2026.12.08 11:23' 같은 시각을 뗀다."""
    return TAIL_DATE.sub("", title).strip()


def make_row(src: dict, url: str, title: str, summary: str = "", author: str | None = None,
             published: datetime | None = None, source_name: str | None = None) -> dict | None:
    title = strip_tail_date(clean(title, 200))
    if len(title) < 6:
        return None
    if src["type"] == "naver":
        # '관련 없음' 신고가 3번 이상 쌓인 매체는 제목에 야구 단어가 있을 때만 받는다
        if (source_name in src.get("_reported", set()) and not any(w in title for w in BASEBALL_WORDS)) \
                or not is_baseball_strict(title, summary, source_name, src.get("_names")):
            return None
    elif src.get("filter_baseball", src["type"] == "rss") and not is_baseball(title, summary):
        return None
    info = classify(title, summary)
    return {
        "url": normalize_url(url),
        "title": title,
        "source": source_name or src["source"],
        "channel_id": src["id"],
        "author": (author or "").strip()[:60] or None,
        "published_at": iso(published),
        "summary": clean(summary, 200) or None,
        **info,
    }


# ---------------------------------------------------------------- 채널 유형별 수집


def collect_rss(src: dict) -> tuple[list[dict], int]:
    rows, http = [], 0
    for url in src["urls"]:
        resp = fetch(url)
        http = resp.status_code
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        for e in feed.entries:
            t = e.get("published_parsed") or e.get("updated_parsed")
            pub = datetime(*t[:6], tzinfo=timezone.utc) if t else None
            row = make_row(src, e.get("link", ""), e.get("title", ""), e.get("summary", ""),
                           e.get("author"), pub)
            if row:
                rows.append(row)
    return rows, http


def collect_html(src: dict) -> tuple[list[dict], int]:
    rows, http, seen = [], 0, set()
    pattern = re.compile(src["article_pattern"])
    yesterday = (datetime.now(KST) - timedelta(days=1)).strftime("%Y%m%d")
    for url in src["urls"]:
        url = url.replace("{yesterday}", yesterday)
        ok, why = robots_allows(url)
        if not ok:
            raise PermissionError(why)
        resp = fetch(url)
        http = resp.status_code
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        best: dict[str, str] = {}
        for a in soup.find_all("a", href=True):
            if pattern.search(a["href"]):
                full = urljoin(resp.url, a["href"])
                text = a.get_text(" ", strip=True)
                # 같은 기사 링크가 여러 개면(제목/요약/사진) 가장 짧은 '제목다운' 글자를 고른다
                if len(text) >= 8 and (full not in best or len(text) < len(best[full])):
                    best[full] = text
        for link, text in best.items():
            n = normalize_url(link)
            if n in seen:
                continue
            seen.add(n)
            row = make_row({**src, "filter_baseball": False}, link, text)
            if row:
                rows.append(row)
        time.sleep(1)
    return rows, http


SOURCE_BY_DOMAIN = {
    "yna.co.kr": "연합뉴스", "newsis.com": "뉴시스", "news1.kr": "뉴스1", "osen.co.kr": "OSEN",
    "sportschosun.com": "스포츠조선", "sports.chosun.com": "스포츠조선", "spotvnews.co.kr": "SPOTV NEWS",
    "xportsnews.com": "엑스포츠뉴스", "sportsseoul.com": "스포츠서울", "isplus.com": "일간스포츠",
    "starnewskorea.com": "스타뉴스", "mydaily.co.kr": "마이데일리", "sports.khan.co.kr": "스포츠경향",
    "sports.donga.com": "스포츠동아", "mk.co.kr": "매일경제", "hankyung.com": "한국경제",
    "edaily.co.kr": "이데일리", "joongang.co.kr": "중앙일보", "chosun.com": "조선일보",
    "donga.com": "동아일보", "hani.co.kr": "한겨레", "khan.co.kr": "경향신문", "sbs.co.kr": "SBS",
    "kbs.co.kr": "KBS", "imbc.com": "MBC", "jtbc.co.kr": "JTBC", "mbn.co.kr": "MBN",
    "sportalkorea.com": "스포탈코리아", "dailian.co.kr": "데일리안", "mt.co.kr": "머니투데이",
    "heraldcorp.com": "헤럴드경제", "asiae.co.kr": "아시아경제", "fnnews.com": "파이낸셜뉴스",
    "news.naver.com": "네이버뉴스", "inews24.com": "아이뉴스24", "tvdaily.co.kr": "티브이데일리",
}


def source_from_url(url: str) -> str:
    host = urlparse(url).netloc.lower().removeprefix("www.").removeprefix("m.")
    for dom, name in SOURCE_BY_DOMAIN.items():
        if host == dom or host.endswith("." + dom):
            return name
    return host


def collect_naver(src: dict) -> tuple[list[dict], int]:
    cid, secret = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
    if not cid or not secret:
        raise RuntimeError("네이버 API 키 미설정")
    since = datetime.now(timezone.utc) - timedelta(hours=src.get("lookback_hours", 3))
    rows, http = [], 0
    for q in src["queries"]:
        for page in range(src.get("max_pages", 3)):
            r = requests.get(
                "https://naverapihub.apigw.ntruss.com/search/v1/news",
                params={"query": q, "display": 100, "start": 1 + page * 100, "sort": "date", "format": "json"},
                headers={"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": secret},
                timeout=TIMEOUT,
            )
            http = r.status_code
            r.raise_for_status()
            items = r.json().get("items", [])
            oldest = None
            for it in items:
                pub = parsedate_to_datetime(it["pubDate"]) if it.get("pubDate") else None
                oldest = pub if (oldest is None or (pub and pub < oldest)) else oldest
                link = it.get("originallink") or it.get("link")
                row = make_row(src, link, it.get("title", ""), it.get("description", ""), None, pub,
                               source_from_url(link))
                if row:
                    rows.append(row)
            if len(items) < 100 or (oldest and oldest < since):
                break  # 충분히 지난 시간까지 봤으면 다음 검색어로
            time.sleep(0.3)
    # 같은 실행 안에서 중복 제거
    uniq = {r["url"]: r for r in rows}
    return list(uniq.values()), http


# ---------------------------------------------------------------- 기사 페이지 메타정보 보완

META_TIME = ["article:published_time", "og:article:published_time", "pubdate", "publishdate",
             "article:published", "dable:published_time", "date"]
META_AUTHOR = ["article:author", "author", "dable:author", "og:article:author"]


def enrich_from_page(url: str) -> dict:
    """새 기사의 발행 시각과 기자명을 기사 페이지 <meta>에서 읽는다(본문은 저장하지 않음)."""
    resp = fetch(url)
    if resp.status_code >= 400:
        return {}
    soup = BeautifulSoup(resp.text[:200_000], "html.parser")
    out: dict = {}
    og = soup.find("meta", attrs={"property": "og:title"})
    if og and og.get("content"):
        title = re.sub(r"\s*[-|:]\s*(스포츠서울|스포티비뉴스|SPOTV NEWS|OSEN|엑스포츠뉴스|스타뉴스|연합뉴스|스포츠조선|.{2,8}뉴스)\s*$", "",
                       og["content"].strip())
        title = strip_tail_date(title)
        if len(title) >= 6:
            out["title"] = title[:200]
    for name in META_TIME:
        tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            try:
                dt = datetime.fromisoformat(tag["content"].strip().replace("Z", "+00:00"))
                out["published_at"] = iso(dt if dt.tzinfo else dt.replace(tzinfo=KST))
                break
            except ValueError:
                continue
    for name in META_AUTHOR:
        tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
        if tag and tag.get("content") and not tag["content"].startswith("http"):
            out["author"] = tag["content"].strip()[:60]
            break
    return out


# ---------------------------------------------------------------- 실행


def run_source(store: Store, src: dict) -> dict:
    started = time.time()
    log = {"channel_id": src["id"], "status": "성공", "found_count": 0, "new_count": 0, "retried": False}
    collector = {"rss": collect_rss, "html": collect_html, "naver": collect_naver}[src["type"]]
    try:
        try:
            rows, http = collector(src)
        except (requests.RequestException, RuntimeError) as first:
            if isinstance(first, RuntimeError) and "미설정" in str(first):
                raise
            log["retried"] = True
            time.sleep(10)
            rows, http = collector(src)
        log["http_status"] = http
        log["found_count"] = len(rows)
        inserted = store.insert_articles(rows)
        log["new_count"] = len(inserted)
        # 목록형 채널: 새 기사만 발행시각·기자명 보완
        if src["type"] == "html":
            for art in inserted[:MAX_DETAIL_FETCH]:
                try:
                    extra = enrich_from_page(art["url"])
                    if extra.get("title"):
                        extra.update(classify(extra["title"]))  # 바로잡은 제목으로 다시 분류
                    if extra:
                        store.patch_article(art["id"], extra)
                except Exception:  # noqa: BLE001 — 보완 실패는 수집 실패로 보지 않음
                    pass
                time.sleep(0.5)
    except PermissionError as exc:
        log.update(status="접근불가", error=str(exc)[:300])
    except requests.HTTPError as exc:
        code = exc.response.status_code if exc.response is not None else None
        log.update(status="접근불가" if code in (401, 403, 429) else "실패", http_status=code,
                   error=f"HTTP {code}")
    except Exception as exc:  # noqa: BLE001
        log.update(status="실패", error=f"{type(exc).__name__}: {exc}"[:300])
        traceback.print_exc()
    log["duration_sec"] = round(time.time() - started, 1)
    try:
        store.log_run(log)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    print(f"[{log['status']}] {src['name']}: 발견 {log['found_count']}건, 신규 {log['new_count']}건"
          + (f" / {log.get('error')}" if log.get("error") else ""))
    return log


def main() -> int:
    cfg = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    sources = [s for s in cfg["sources"] if s.get("enabled", True)]
    store = Store()
    store.upsert_channels([
        {"id": s["id"], "name": s["name"], "grp": s.get("grp"), "type": s["type"],
         "url": (s.get("urls") or [None])[0], "enabled": s.get("enabled", True)}
        for s in cfg["sources"]
    ])
    # 네이버 검색 거르기에 쓸 선수 이름: 언론사에서 직접 모은 최근 기사 제목에서 뽑는다
    try:
        recent = store._req("GET", "articles?select=title&channel_id=neq.naver_search&order=id.desc&limit=3000").json()
        names = player_names([r["title"] for r in recent])
    except Exception as e:  # noqa: BLE001 — 이름 목록이 없어도 수집은 계속
        print("선수 이름 목록 실패:", e)
        names = set()
    # 사이트에서 '관련 없음'으로 신고된 기사를 매체별로 세어, 3번 이상인 매체(스포츠 매체 제외)는 더 엄격하게 거른다
    try:
        reps = store._req("GET", "articles?select=source&post_status=eq.%EA%B4%80%EB%A0%A8%20%EC%97%86%EC%9D%8C"
                                 "&channel_id=eq.naver_search&limit=5000").json()
        from collections import Counter
        reported = {k for k, v in Counter(r["source"] for r in reps).items() if v >= 3 and k not in SPORTS_OUTLETS}
    except Exception as e:  # noqa: BLE001
        print("신고 목록 실패:", e)
        reported = set()
    if reported:
        print("신고 3회 이상 매체(엄격 적용):", ", ".join(sorted(reported)))
    for s in sources:
        if s["type"] == "naver":
            s["_names"] = names
            s["_reported"] = reported
    logs = [run_source(store, s) for s in sources]
    total_new = sum(l["new_count"] for l in logs)
    failed = [l["channel_id"] for l in logs if l["status"] != "성공"]
    summary = (f"## 수집 결과 ({datetime.now(KST):%Y-%m-%d %H:%M} KST)\n\n"
               f"- 신규 기사: {total_new}건\n- 실패 채널: {', '.join(failed) or '없음'}\n\n"
               "| 채널 | 상태 | 발견 | 신규 | 오류 |\n|---|---|---|---|---|\n"
               + "\n".join(f"| {l['channel_id']} | {l['status']} | {l['found_count']} | {l['new_count']} | "
                           f"{(l.get('error') or '').replace('|', '/')} |" for l in logs) + "\n")
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
