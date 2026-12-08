"""2026-12-08 사용자 승인: 네이버 검색 잡음 기사 삭제 (야구 관련으로 보이는 기사는 남김). 1회 실행용."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import is_baseball_strict, player_names  # noqa: E402
from collect import Store  # noqa: E402
from report import get  # noqa: E402

KEEP_STATUS = {"포스팅 후보", "작성 예정", "작성 중", "발행 완료"}
# 새 규칙에는 걸렸지만 야구 기사라서 남기는 것 (제목 기준)
KEEP_TITLE = re.compile(r"톨허스트|Lions|안현민|박용택|이대호|캡틴|따뜻한 나눔|이택근|니시오카|아기곰|두산|시라카와|씁찬호|韓日전|한일전|최고참|하주석|박병호|김태균|오승환|프리미어")


def main() -> int:
    store = Store()
    arts = get("articles?select=id,title,summary,source,post_status&channel_id=eq.naver_search")
    names = player_names([r["title"] for r in get("articles?select=title&channel_id=neq.naver_search")])
    cand = [a for a in arts if not is_baseball_strict(a["title"], a["summary"], a["source"], names)
            and a["post_status"] not in KEEP_STATUS]
    keep = [a for a in cand if KEEP_TITLE.search(a["title"])]
    noise = [a for a in cand if not KEEP_TITLE.search(a["title"])]
    for i in range(0, len(noise), 100):
        ids = ",".join(str(a["id"]) for a in noise[i:i + 100])
        store._req("DELETE", f"articles?id=in.({ids})", headers={"Prefer": "return=minimal"})
    print(f"삭제 {len(noise)}건 / 야구 기사라 남김 {len(keep)}건")
    for a in keep:
        print(" 남김:", a["title"][:60])
    for a in noise:
        print(" 삭제:", a["title"][:60], f"({a['source']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
