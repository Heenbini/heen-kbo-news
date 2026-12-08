"""규칙을 바꾼 뒤 이미 저장된 기사의 구단·분류·중요도를 새 규칙으로 다시 매긴다.

네이버 검색으로 들어온 기사 중 새 기준(야구 단어 필수)을 통과하지 못하는 것은 지우지 않고
'정리 후보'로 보고서에만 남긴다. 삭제는 사용자 확인 후 별도로 한다.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import classify, is_baseball_strict  # noqa: E402
from collect import Store  # noqa: E402
from report import get  # noqa: E402

FIELDS = ("teams", "category", "nature", "importance", "important_tags")


def main() -> int:
    store = Store()
    arts = get("articles?select=id,url,title,source,channel_id,summary," + ",".join(FIELDS))
    changed, noise = [], []
    for a in arts:
        new = classify(a["title"], a["summary"])
        if any(new[f] != a[f] for f in FIELDS):
            changed.append({"id": a["id"], "url": a["url"], "title": a["title"], "source": a["source"],
                            "channel_id": a["channel_id"], **new})
        if a["channel_id"] == "naver_search" and not is_baseball_strict(a["title"], a["summary"]):
            noise.append(a)
    # id는 자동번호라 덮어쓸 수 없으므로, 같은 결과끼리 묶어서 PATCH로 갱신
    import json as _json
    groups: dict[str, list[int]] = {}
    for c in changed:
        key = _json.dumps({f: c[f] for f in FIELDS}, ensure_ascii=False, sort_keys=True)
        groups.setdefault(key, []).append(c["id"])
    for key, ids in groups.items():
        for i in range(0, len(ids), 150):
            chunk = ",".join(str(x) for x in ids[i:i + 150])
            store._req("PATCH", f"articles?id=in.({chunk})", json=_json.loads(key),
                       headers={"Prefer": "return=minimal"})
    lines = [f"# 재분류 결과", "", f"- 전체 {len(arts)}건 중 {len(changed)}건 분류 갱신",
             f"- 야구 아님 의심(네이버 검색분, 삭제하지 않음): {len(noise)}건", ""]
    lines += [f"  - {a['title'][:60]} ({a['source']})" for a in noise[:40]]
    out = Path(__file__).resolve().parent.parent / "results" / "reclassify.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
