"""'관련 없음'으로 신고된 기사 목록을 출력한다 (Claude가 거르기 규칙을 고칠 때 참고, 읽기만 함)."""
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import get  # noqa: E402

rows = get("articles?select=id,title,summary,source,channel_id&post_status=eq.%EA%B4%80%EB%A0%A8%20%EC%97%86%EC%9D%8C&order=id.desc")
print(f"신고된 기사 {len(rows)}건")
print("매체별:", Counter(r["source"] for r in rows).most_common(15))
print("채널별:", Counter(r["channel_id"] for r in rows).most_common())
for r in rows:
    print(f"- [{r['channel_id']}] {r['title']} ({r['source']})")
    print(f"    소개글: {(r['summary'] or '')[:150]}")
