"""수집 검증 보고서. 창고에 쌓인 기사를 채널·언론사·중요도별로 세고, 누락·중복 의심을 점검한다.

결과는 results/collect_report.md 에 저장된다(수동 실행 때만). 기사 본문은 다루지 않는다.
"""

from __future__ import annotations

import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))


def get(path: str) -> list[dict]:
    base = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
    key = os.environ["SUPABASE_SERVICE_KEY"]
    h = {"apikey": key}
    if not key.startswith("sb_"):
        h["Authorization"] = f"Bearer {key}"
    rows, start = [], 0
    while True:
        r = requests.get(base + path, headers={**h, "Range": f"{start}-{start + 999}"}, timeout=30)
        r.raise_for_status()
        batch = r.json()
        rows += batch
        if len(batch) < 1000:
            return rows
        start += 1000


def norm_title(t: str) -> str:
    t = re.sub(r"\[.*?\]|\(.*?\)|['\"‘’“”…·,.!?]", " ", t)
    return re.sub(r"\s+", "", t)[:30]


def main() -> int:
    arts = get("articles?select=id,title,source,channel_id,published_at,first_seen_at,teams,category,nature,importance,important_tags,author&order=first_seen_at.desc")
    status = get("channel_status?select=*")
    now = datetime.now(KST)
    L = [f"# 수집 검증 보고서", "", f"- 작성: {now:%Y-%m-%d %H:%M} KST", f"- 저장된 기사: **{len(arts)}건**", ""]

    L += ["## 채널 상태", "", "| 채널 | 상태 | 마지막 결과 | 마지막 신규 | 누적 | 연속 실패 | 오류 |", "|---|---|---|---|---|---|---|"]
    for s in sorted(status, key=lambda x: x["channel_id"]):
        L.append(f"| {s['name']} | {s['health']} | {s['last_status'] or '-'} | {s['last_new_count'] or 0} | "
                 f"{s['total_articles']} | {s['consecutive_failures']} | {(s['last_error'] or '').replace('|', '/')[:80]} |")

    by_source = Counter(a["source"] for a in arts)
    L += ["", "## 언론사별 기사 수 (상위 25)", "", "| 언론사 | 건수 |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in by_source.most_common(25)]

    teams = Counter(t for a in arts for t in a["teams"])
    L += ["", "## 구단별", "", " · ".join(f"{k} {v}" for k, v in teams.most_common())]

    cats = Counter(a["category"] for a in arts)
    natures = Counter(a["nature"] for a in arts)
    L += ["", "## 분류 / 기사 성격", "", " · ".join(f"{k} {v}" for k, v in cats.most_common()),
          "", " · ".join(f"{k} {v}" for k, v in natures.most_common())]

    with_pub = sum(1 for a in arts if a["published_at"])
    with_author = sum(1 for a in arts if a["author"])
    L += ["", "## 정보 채움 비율", "",
          f"- 발행 시각 있음: {with_pub}/{len(arts)}", f"- 기자명 있음: {with_author}/{len(arts)}"]

    # 직접 수집 vs 네이버로만 잡힌 기사 → 직접 수집이 놓치는 부분 확인
    naver_only = [a for a in arts if a["channel_id"] == "naver_search"]
    ns = Counter(a["source"] for a in naver_only)
    L += ["", "## 네이버 검색으로만 잡힌 기사 (직접 수집이 못 본 것)", "",
          f"총 {len(naver_only)}건. 언론사 상위: " + ", ".join(f"{k} {v}" for k, v in ns.most_common(12))]

    # 같은 사건 다른 언론사 (제목 앞부분이 비슷한 기사 묶음) — 이슈 묶기 준비용 점검
    groups = defaultdict(list)
    for a in arts:
        groups[norm_title(a["title"])[:12]].append(a)
    multi = sorted((g for g in groups.values() if len({x["source"] for x in g}) >= 3), key=len, reverse=True)[:8]
    L += ["", "## 여러 언론사가 같이 다룬 소식 (예시)", ""]
    for g in multi:
        L.append(f"- {g[0]['title'][:50]} — {len(g)}건 ({', '.join(sorted({x['source'] for x in g})[:6])})")

    imp = [a for a in arts if a["importance"] == 2][:15]
    L += ["", "## 중요 뉴스 예시 (최근 15)", ""]
    L += [f"- [{a['nature']}] {a['title'][:60]} — {a['source']} ({', '.join(a['important_tags'])})" for a in imp]

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "collect_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
