"""같은 사건을 다룬 기사를 '이슈'로 묶는다. 매시간 수집 뒤에 실행.

방법(무료, AI 없음):
- 최근 72시간 기사 제목을 낱말로 쪼갠 뒤, 흔한 낱말(프로야구, 충격 등)은 가중치를 낮게,
  드문 낱말(선수 이름, '195억' 같은 숫자)은 높게 준다(IDF).
- 두 제목이 드문 낱말을 2개 이상 공유하고 겹침 점수가 기준 이상이면 같은 사건으로 본다.
- 이미 이슈가 있는 기사와 비슷하면 그 이슈에 붙이고(후속 기사), 아니면 새 이슈를 만든다.
- 기사가 1건뿐인 소식은 이슈를 만들지 않는다.
"""

from __future__ import annotations

import math
import os
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import is_photo  # noqa: E402
from collect import Store  # noqa: E402
from report import get  # noqa: E402

KST = timezone(timedelta(hours=9))
WINDOW_HOURS = 72
THRESHOLD = 0.45      # 겹침 점수 기준
MIN_RARE_SHARED = 2   # 공유해야 하는 의미 있는 낱말 수(구단명·흔한 낱말 제외)
COMMON_RATIO = 0.10   # 전체 제목의 10% 넘게 나오는 낱말은 흔한 낱말로 봄

STOP = set("""
프로야구 야구 KBO 기자 단독 오피셜 공식발표 공식 발표 충격 대박 초대박 결국 드디어 마침내 전격 역대 최고
이유 왜 어떻게 무슨 이번 올해 내년 지난해 시즌 선수 감독 구단 팬 팬들 한국 국내 현장 인터뷰 포토 영상
속보 종합 단독+ 2026 2027 vs 관련 소식 공개 확정 계약 영입 잔류 이적 FA 외국인 재계약 상황 생각 기대
""".split())
PARTICLE = re.compile(r"(으로|에서|까지|에게|한테|이다|였다|했다|한다|하는|하고|으로써|은|는|이|가|을|를|의|와|과|도|에|로|만)$")


def tokens(title: str) -> set[str]:
    t = re.sub(r"\[[^\]]*\]|<[^>]*>|\([^)]*\)", " ", title)
    t = re.sub(r"[\"'‘’“”…·,.!?~:;/|→←+=\-]", " ", t)
    out = set()
    for w in t.split():
        if len(w) >= 3:
            w = PARTICLE.sub("", w)
        w = re.sub(r"억원$", "억", w)
        w = re.sub(r"(\d+)원$", r"\1", w)
        if len(w) >= 2 and w not in STOP and not w.isdigit():
            out.add(w.upper() if w.isascii() else w)
    return out


def main() -> int:
    store = Store()
    since = (datetime.now(timezone.utc) - timedelta(hours=WINDOW_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")  # 주소에 + 가 들어가면 공백으로 바뀌므로 Z 표기
    arts = get("articles?select=id,title,teams,source,nature,issue_id,first_seen_at,published_at"
               f"&first_seen_at=gte.{since}&order=first_seen_at.asc"
               "&post_status=not.in.(%EC%88%A8%EA%B9%80,%EA%B4%80%EB%A0%A8%20%EC%97%86%EC%9D%8C)")  # 숨김·관련 없음 제외
    arts = [a for a in arts if not is_photo(a["title"])]  # 포토 기사는 이슈로 묶지 않음
    toks = {a["id"]: tokens(a["title"]) for a in arts}
    df = Counter(w for ts in toks.values() for w in ts)
    n = max(len(arts), 1)
    idf = {w: math.log((n + 1) / (c + 0.5)) for w, c in df.items()}
    team_words = {"한화", "이글스", "LG", "트윈스", "KT", "위즈", "삼성", "라이온즈", "두산", "베어스", "SSG",
                  "랜더스", "롯데", "자이언츠", "NC", "다이노스", "KIA", "기아", "타이거즈", "키움", "히어로즈"}
    informative = {w for w, c in df.items() if c <= max(3, n * COMMON_RATIO) and w not in team_words}

    def score(a: set[str], b: set[str]) -> tuple[float, int]:
        shared = a & b
        if not shared:
            return 0.0, 0
        wa, wb = sum(idf[w] for w in a), sum(idf[w] for w in b)
        s = sum(idf[w] for w in shared) / max(min(wa, wb), 1e-6)
        return s, sum(1 for w in shared if w in informative)

    # 묶음(클러스터): 기존 이슈부터 씨앗으로
    clusters: list[dict] = []
    by_issue: dict[int, dict] = {}
    for a in arts:
        if a["issue_id"]:
            c = by_issue.get(a["issue_id"])
            if not c:
                c = {"issue_id": a["issue_id"], "members": []}
                by_issue[a["issue_id"]] = c
                clusters.append(c)
            c["members"].append(a)

    for a in arts:
        if a["issue_id"]:
            continue
        ta = toks[a["id"]]
        best, best_s = None, 0.0
        for c in clusters:
            # 구단이 서로 다르면 다른 사건 (둘 다 구단 정보가 있을 때만)
            ct = {t for m in c["members"] for t in m["teams"]}
            if a["teams"] and ct and not (set(a["teams"]) & ct):
                continue
            # 평균 연결: 묶음 안 기사들과의 평균 점수
            ss = [score(ta, toks[m["id"]]) for m in c["members"][-8:]]
            avg = sum(s for s, _ in ss) / len(ss)
            rare = max(r for _, r in ss)
            if avg >= THRESHOLD and rare >= MIN_RARE_SHARED and avg > best_s:
                best, best_s = c, avg
        if best:
            best["members"].append(a)
        else:
            clusters.append({"issue_id": None, "members": [a]})

    created = attached = 0
    report = []
    for c in clusters:
        new_members = [m for m in c["members"] if not m["issue_id"]]
        if len(c["members"]) < 2 or not new_members:
            continue
        if not c["issue_id"]:
            rep = next((m for m in c["members"] if m["nature"] == "공식발표"), None) or \
                max(c["members"], key=lambda m: sum(score(toks[m["id"]], toks[o["id"]])[0] for o in c["members"]))
            r = store._req("POST", "issues", json={"title": rep["title"][:120]},
                           headers={"Prefer": "return=representation"})
            c["issue_id"] = r.json()[0]["id"]
            created += 1
        else:
            store._req("PATCH", f"issues?id=eq.{c['issue_id']}", json={"updated_at": datetime.now(timezone.utc).isoformat()},
                       headers={"Prefer": "return=minimal"})
        ids = ",".join(str(m["id"]) for m in new_members)
        store._req("PATCH", f"articles?id=in.({ids})", json={"issue_id": c["issue_id"]},
                   headers={"Prefer": "return=minimal"})
        attached += len(new_members)
        report.append((len(c["members"]), c["members"]))

    print(f"이슈 새로 만듦 {created}개, 기사 {attached}건 묶음")
    if os.environ.get("WRITE_REPORT"):
        report.sort(key=lambda x: -x[0])
        L = ["# 기사 묶기 점검", "", f"- 최근 {WINDOW_HOURS}시간 기사 {len(arts)}건", f"- 새 이슈 {created}개, 묶인 기사 {attached}건", ""]
        for size, mem in report[:25]:
            srcs = sorted({m["source"] for m in mem})
            L.append(f"## ({size}건) {mem[0]['title'][:60]}")
            L.append(f"언론사 {len(srcs)}곳: {', '.join(srcs[:8])}")
            L += [f"- {m['title'][:70]}" for m in mem[:6]]
            L.append("")
        out = Path(__file__).resolve().parent.parent / "results" / "issues_report.md"
        out.parent.mkdir(exist_ok=True)
        out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
