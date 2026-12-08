"""네이버 검색으로 들어온 기사 중 새 기준(is_baseball_strict)에 안 맞는 것을 찾고, 제목 끝 날짜를 정리한다.

- 기본: 삭제 후보 목록만 출력 (지우지 않음)
- DELETE=1 일 때만 삭제. 포스팅 진행 중인 기사(후보·작성 예정·작성 중·발행 완료)는 지우지 않음
- 제목 끝 '2026.12.08 11:23' 같은 시각은 기사·이슈 모두 바로 정리
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import is_baseball_strict, player_names  # noqa: E402
from collect import Store, strip_tail_date  # noqa: E402
from report import get  # noqa: E402

KEEP = {"포스팅 후보", "작성 예정", "작성 중", "발행 완료"}


def main() -> int:
    store = Store()
    arts = get("articles?select=id,title,summary,source,post_status&channel_id=eq.naver_search")
    names = player_names([r["title"] for r in get("articles?select=title&channel_id=neq.naver_search")])
    noise = [a for a in arts
             if not is_baseball_strict(a["title"], a["summary"], a["source"], names) and a["post_status"] not in KEEP]
    print(f"네이버 검색 기사 {len(arts)}건 중 삭제 후보 {len(noise)}건")
    for a in noise:
        print(" -", a["id"], a["title"][:70], f"({a['source']})")
    if os.environ.get("DELETE") == "1":
        for i in range(0, len(noise), 100):
            ids = ",".join(str(a["id"]) for a in noise[i:i + 100])
            store._req("DELETE", f"articles?id=in.({ids})", headers={"Prefer": "return=minimal"})
        print(f"삭제 완료: {len(noise)}건")
    else:
        print("(목록만 확인. 지우지 않았음)")

    fixed = 0
    for table in ("articles", "issues"):
        rows = get(f"{table}?select=id,title")
        for r in rows:
            t = strip_tail_date(r["title"] or "")
            if t and t != r["title"]:
                store._req("PATCH", f"{table}?id=eq.{r['id']}", json={"title": t}, headers={"Prefer": "return=minimal"})
                fixed += 1
                print(f" 제목 정리 [{table}] {r['title'][-40:]} -> …{t[-25:]}")
    print(f"제목 끝 시각 정리: {fixed}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
