"""규칙 조정용: 네이버 검색 기사(제목·소개글)와 언론사 직접 수집 기사 제목을 로그로 출력 (읽기만 함)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import get  # noqa: E402
print("DUMP_START")
for r in get("articles?select=id,title,summary,source,post_status&channel_id=eq.naver_search"):
    print(json.dumps({"k": "n", **r}, ensure_ascii=False))
for r in get("articles?select=id,title&channel_id=neq.naver_search"):
    print(json.dumps({"k": "d", **r}, ensure_ascii=False))
print("DUMP_END")
