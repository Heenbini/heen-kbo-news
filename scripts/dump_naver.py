"""네이버 검색 기사 제목·소개글을 로그로 출력 (거르기 규칙 조정용, 읽기만 함)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import get  # noqa: E402
rows = get("articles?select=id,title,summary,source,post_status&channel_id=eq.naver_search")
print("DUMP_START")
for r in rows:
    print(json.dumps(r, ensure_ascii=False))
print("DUMP_END")
