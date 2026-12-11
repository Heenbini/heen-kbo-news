"""2026-12-11: 새 거르기 규칙에 안 맞는 기존 기사를 '숨김'으로 돌리고(지우지 않음, 수집 상태 탭에서 되돌리기 가능),
해외야구(MLB·NPB) 분류를 기존 기사에 적용한다. 포스팅 진행 중이거나 이미 숨김·신고된 기사는 건드리지 않는다."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import is_baseball_list, is_baseball_strict, is_junk, player_names  # noqa: E402
from collect import Store  # noqa: E402
from report import get  # noqa: E402

HTML = {"yna_list_baseball", "osen_list_baseball", "chosun_list_baseball", "spotv_list_kbo", "xports_list_baseball",
        "starnews_list_baseball", "sportsseoul_list_baseball"}


def main() -> int:
    store = Store()
    arts = get("articles?select=id,title,summary,source,channel_id,post_status")
    names = player_names([a["title"] for a in arts if a["channel_id"] != "naver_search"])
    hide, why = [], Counter()
    for a in arts:
        if a["post_status"] not in ("미확인", "확인 완료"):
            continue
        t = a["title"]
        if is_junk(t):
            reason = "연예·화보·후원"
        elif a["channel_id"] == "naver_search" and not is_baseball_strict(t, a["summary"], a["source"], names):
            reason = "네이버 검색 잡음"
        elif a["channel_id"] in HTML and not is_baseball_list(t, names):
            reason = "목록 페이지 섞임"
        else:
            continue
        hide.append(a)
        why[reason] += 1
    for i in range(0, len(hide), 100):
        ids = ",".join(str(a["id"]) for a in hide[i:i + 100])
        store._req("PATCH", f"articles?id=in.({ids})", json={"post_status": "숨김"}, headers={"Prefer": "return=minimal"})
    print(f"숨김 처리 {len(hide)}건:", dict(why))
    for a in hide:
        print(" -", a["title"][:60], f"({a['source']}, {a['channel_id']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
