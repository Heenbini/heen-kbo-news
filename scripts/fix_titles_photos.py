"""1회성 보정: (1) 목록 링크 글자가 요약문까지 붙어 들어간 제목을 기사 페이지의 og:title로 바로잡고,
(2) 포토 기사를 '포토'로 분류해 이슈 묶음에서 빼고, (3) 기사가 1건 이하로 남은 이슈를 정리한다."""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import classify, is_photo  # noqa: E402
from collect import Store, enrich_from_page  # noqa: E402
from report import get  # noqa: E402

POLLUTED = re.compile(r"(기자\]|기자\) |=\S+ 기자|\| .{2,10} 기자)")


def main() -> int:
    store = Store()
    arts = get("articles?select=id,url,title,channel_id,issue_id")
    fixed = 0
    for a in arts:
        if POLLUTED.search(a["title"]) or len(a["title"]) > 90:
            try:
                extra = enrich_from_page(a["url"])
            except Exception:  # noqa: BLE001
                extra = {}
            if extra.get("title"):
                extra.update(classify(extra["title"]))
                store.patch_article(a["id"], extra)
                a["title"] = extra["title"]
                fixed += 1
            time.sleep(0.4)
    photos = [a for a in arts if is_photo(a["title"])]
    for i in range(0, len(photos), 150):
        ids = ",".join(str(a["id"]) for a in photos[i:i + 150])
        store._req("PATCH", f"articles?id=in.({ids})", json={"category": "포토", "issue_id": None},
                   headers={"Prefer": "return=minimal"})
    # 기사 1건 이하로 남은 이슈 정리
    rows = get("articles?select=issue_id&issue_id=not.is.null")
    from collections import Counter
    cnt = Counter(r["issue_id"] for r in rows)
    issues = get("issues?select=id")
    lonely = [i["id"] for i in issues if cnt.get(i["id"], 0) <= 1]
    for i in range(0, len(lonely), 150):
        ids = ",".join(str(x) for x in lonely[i:i + 150])
        store._req("PATCH", f"articles?issue_id=in.({ids})", json={"issue_id": None}, headers={"Prefer": "return=minimal"})
        store._req("DELETE", f"issues?id=in.({ids})", headers={"Prefer": "return=minimal"})
    print(f"제목 바로잡음 {fixed}건, 포토 분류 {len(photos)}건, 빈 이슈 정리 {len(lonely)}개")
    return 0


if __name__ == "__main__":
    sys.exit(main())
