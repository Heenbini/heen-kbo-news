"""2026-12-11: cleanup_junk.py가 숨긴 것 중 야구 기사(규칙이 지나쳤던 것)를 되돌린다. 제목으로 콕 집어 되돌림."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect import Store  # noqa: E402
from report import get  # noqa: E402

RESTORE = re.compile(
    r"누가 진짜 홍창기인가|ML 선수들 금지 약물|구자욱은 실리를|톨허스트|Korean Series champions Lions|안현민|시라카와|씁찬호|"
    r"아기곰들|최고참 전역하는데|韓日전, 더 이상|니시오카|박민우 ‘|곽빈"
)


def main() -> int:
    store = Store()
    rows = get("articles?select=id,title&post_status=eq.%EC%88%A8%EA%B9%80")
    back = [r for r in rows if RESTORE.search(r["title"])]
    if back:
        ids = ",".join(str(r["id"]) for r in back)
        store._req("PATCH", f"articles?id=in.({ids})", json={"post_status": "확인 완료"}, headers={"Prefer": "return=minimal"})
    print(f"되돌림 {len(back)}건")
    for r in back:
        print(" -", r["title"][:60])
    return 0


if __name__ == "__main__":
    sys.exit(main())
