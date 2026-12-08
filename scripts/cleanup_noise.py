"""네이버 검색으로 들어온 기사 중 '야구 아님'(증권·e스포츠 등)을 삭제한다. 사용자 승인 후 1회 실행용."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import is_baseball_strict  # noqa: E402
from collect import Store  # noqa: E402
from report import get  # noqa: E402


def main() -> int:
    store = Store()
    arts = get("articles?select=id,title,summary,source&channel_id=eq.naver_search")
    noise = [a for a in arts if not is_baseball_strict(a["title"], a["summary"])]
    for i in range(0, len(noise), 100):
        ids = ",".join(str(a["id"]) for a in noise[i:i + 100])
        store._req("DELETE", f"articles?id=in.({ids})", headers={"Prefer": "return=minimal"})
    print(f"삭제: {len(noise)}건")
    for a in noise:
        print(" -", a["title"][:60], f"({a['source']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
