"""기사 제목·소개글로 야구 여부, 관련 구단, 분류, 기사 성격, 중요도를 정한다.

AI 없이 키워드 규칙만 쓴다(무료·예측 가능). 규칙은 여기서 고치면 다음 실행부터 반영된다.
"""

from __future__ import annotations

import re

# 야구 기사인지 판단할 때 쓰는 단어 (농구·배구도 같은 기업 팀명이 있어서 기업명만으로는 판단하지 않음)
BASEBALL_WORDS = [
    "야구", "KBO", "이글스", "트윈스", "위즈", "라이온즈", "베어스", "랜더스", "자이언츠",
    "다이노스", "타이거즈", "히어로즈", "투수", "타자", "홈런", "마운드", "불펜", "포수",
    "내야수", "외야수", "유격수", "선발", "타율", "평균자책", "세이브", "WBSC", "APBC",
    "프리미어12", "프리미어 12", "WBC", "퓨처스", "드래프트", "골든글러브", "한국시리즈", "MLB", "메이저리그",
]

TEAMS = {
    "한화": ["한화", "이글스"],
    "LG": ["LG", "트윈스"],
    "KT": ["KT", "kt", "위즈"],
    "삼성": ["삼성", "라이온즈"],
    "두산": ["두산", "베어스"],
    "SSG": ["SSG", "랜더스"],
    "롯데": ["롯데", "자이언츠"],
    "NC": ["NC", "다이노스"],
    "KIA": ["KIA", "기아", "타이거즈"],
    "키움": ["키움", "히어로즈"],
}
NATIONAL = ["국가대표", "대표팀", "WBSC", "APBC", "프리미어12", "WBC", "아시안게임", "올림픽", "U-23", "U-18"]

# (분류명, 키워드) — 위에서부터 먼저 맞는 것으로 정한다
CATEGORIES = [
    ("트레이드", ["트레이드"]),
    ("감독·코치", ["감독 선임", "신임 감독", "사령탑", "코치", "감독 교체", "경질", "코칭스태프"]),
    ("외국인·아시아쿼터", ["외국인", "외인", "아시아쿼터", "AQ"]),
    ("FA·계약", ["FA", "다년계약", "비FA", "재계약", "계약", "잔류", "연봉", "영입", "방출", "보류", "은퇴"]),
    ("국가대표", NATIONAL),
    ("부상·재활", ["부상", "수술", "재활", "검진", "이탈"]),
    ("훈련·캠프", ["캠프", "마무리캠프", "전지훈련", "훈련"]),
    ("규정·KBO 발표", ["규정", "규약", "KBO 이사회", "KBO 발표", "제도", "샐러리캡", "ABS", "피치클락"]),
    ("시상·기록", ["골든글러브", "시상", "MVP", "기록", "신인왕"]),
    ("경기", ["승리", "패배", "연승", "연패", "경기", "홈런", "선발 등판", "세이브"]),
    ("인터뷰", ["인터뷰", "일문일답", "소감"]),
]

IMPORTANT_RULES = [
    ("외국인·아시아쿼터 이동", ["외국인", "외인", "아시아쿼터"], ["영입", "재계약", "방출", "계약", "결별", "교체"]),
    ("FA·다년계약", ["FA", "다년계약", "비FA"], ["계약", "잔류", "이적", "영입", "총액", "억"]),
    ("트레이드", ["트레이드"], []),
    ("선수 영입·재계약·방출", ["영입", "재계약", "방출", "이적", "잔류"], []),
    ("감독·코치진 인선", ["감독", "코치", "사령탑", "코칭스태프"], ["선임", "교체", "경질", "취임", "계약", "영입", "사임"]),
    ("국가대표", NATIONAL, ["명단", "엔트리", "일정", "평가전", "소집", "발탁", "승리", "패배", "결과", "감독", "사령탑"]),
    ("KBO 공식 발표·규정", ["KBO", "규정", "규약", "이사회"], ["발표", "변경", "도입", "확정", "의결"]),
]


def text_of(title: str, summary: str | None = "") -> str:
    return f"{title} {summary or ''}"


OTHER_SPORTS = [
    "농구", "배구", "축구", "KBL", "WKBL", "V리그", "K리그", "골프", "LPGA", "KLPGA", "PGA", "핸드볼",
    "소닉붐", "세이커스", "썬더스", "점보스", "위너스", "블루팡스", "스카이워커스", "하이패스", "흥국생명",
    "프로미", "페퍼", "정관장", "현대캐피탈", "대한항공", "도로공사", "e스포츠", "LCK", "T1", "젠지",
]

# 해외야구(MLB·NPB) 표시: 제목에 이 말이 있으면 '해외' 태그, 국내 구단명이 없으면 '해외야구'로 분류해 해외 탭으로 보냄
OVERSEAS = [
    "MLB", "메이저리그", "빅리그", "빅리거", "마이너리그", "윈터미팅", "NPB", "일본프로야구", "일본 프로야구",
    "다저스", "LAD", "양키스", "메츠", "컵스", "샌프란시스코", "샌디에이고", "시애틀", "텍사스", "토론토", "블루제이스",
    "보스턴", "레드삭스", "애틀랜타", "휴스턴", "필라델피아", "필리스", "밀워키", "디트로이트", "탬파베이", "볼티모어",
    "미네소타", "클리블랜드", "가디언스", "피츠버그", "파이리츠", "신시내티", "캔자스시티", "애슬레틱스", "에인절스",
    "화이트삭스", "애리조나", "콜로라도", "마이애미", "말린스", "워싱턴 내셔널스",
    "요미우리", "한신", "소프트뱅크", "니혼햄", "지바 롯데", "지바롯데", "라쿠텐", "세이부", "오릭스", "야쿠르트",
    "주니치", "히로시마", "요코하마", "DeNA",
    "오타니", "이정후", "김혜성", "김하성", "배지환", "고우석", "야마모토", "사사키", "다루빗슈", "이마나가", "스쿠벌",
]
_OVERSEAS_ML = re.compile(r"(?<![A-Za-z])ML(?![A-Za-z])")

# 야구 기사가 아닌 연예·화보·퀴즈·후원 소식 표시 (제목 기준). 언론사 야구 목록 페이지에 섞여 오는 것들
JUNK = re.compile(
    r"엑's 이슈|엑's HD포토|♥|비키니|몸매|볼륨|노출|타투|드라마|예능|시청률|퀴즈|정답|비서진|개인정보|유출|"
    r"장학재단|후원금|기부금|기부금 전달|간추린"
)


def is_overseas(title: str) -> bool:
    return any(w in title for w in OVERSEAS) or bool(_OVERSEAS_ML.search(title))


def is_junk(title: str) -> bool:
    return bool(JUNK.search(title))


# 소개글에만 있을 때도 믿을 수 있는 야구 단어 (선발·세이브·타자 같은 말은 일반 기사에도 흔해서 제외)
STRONG_WORDS = [
    "야구", "KBO", "이글스", "트윈스", "위즈", "라이온즈", "베어스", "랜더스", "자이언츠", "다이노스",
    "타이거즈", "히어로즈", "퓨처스", "한국시리즈", "골든글러브", "메이저리그", "MLB", "WBSC", "프리미어12",
]
# 제목에 있으면 야구 선수 이동·인사 기사일 가능성이 큰 말 (소개글의 야구 단어와 함께 있을 때만 인정)
MOVE_WORDS = ["FA", "잔류", "계약", "영입", "방출", "트레이드", "감독", "코치", "은퇴", "연봉", "외국인", "아시아쿼터"]
# 경제·산업 묶음 기사 머리말: [산업 브리핑], [경제브리핑], [증시] 등
DIGEST = re.compile(r"[\[【<]\s*[^\]】>]*(브리핑|경제|산업|증시|증권|마켓|부동산|유통|재계|금융|IT|게임|이슈 ?종합|오늘의)[^\]】>]*[\]】>]")
# 구단 모기업 계열사 이름 (예: LG전자, 롯데이노베이트) — 구단명으로 치지 않음
CORP = re.compile(r"(한화|LG|KT|kt|삼성|두산|SSG|롯데|NC|기아|KIA|키움)\s?(전자|화학|유플러스|생활건강|디스플레이|이노텍|에너지|그룹|증권|건설|물산|생명|화재|카드|중공업|바이오|제약|이노베이트|웰스토리|푸드|칠성|마트|백화점|쇼핑|하이마트|캐피탈|에어로스페이스|오션|솔루션|시스템|SDI|SDS|중앙연구소|글로벌|엔씨|소프트|모비스|자동차|스틸|케미칼|정보통신|텔레콤|은행|손해보험|이마트|닷컴|ENM|씨엔씨|건설부문)")
NOT_BASEBALL = ["e스포츠", "LCK", "롤드컵", "증권", "그룹 회장", "OTT", "증시", "실적", "공시", "이노베이트", "코튼시드", "계열사", "MICE", "마이스"]


# 스포츠 전문 매체 — 소개글에 확실한 야구 단어가 있으면 제목에 단서가 없어도 받아 줌
SPORTS_OUTLETS = {"OSEN", "스포츠조선", "SPOTV NEWS", "엑스포츠뉴스", "스포츠서울", "일간스포츠", "스타뉴스",
                  "마이데일리", "스포츠경향", "스포츠동아", "스포탈코리아", "mhnse.com", "sportsworldi.com",
                  "spochoo.com", "maniareport.com", "dailysportshankook.co.kr", "stoo.com"}
# 제목에 있으면 스포츠 기사일 가능성이 큰 말 (소개글의 확실한 야구 단어와 함께 있을 때만 인정)
SPORT_TITLE_WORDS = ["MVP", "GG", "황금장갑", "골든", "시상식", "신인왕", "타격왕", "한일전", "빅리거", "베이스볼",
                     "스토브리그", "구단", "연봉", "선수", "시즌", "감독", "코치", "계약", "잔류", "영입", "방출",
                     "이적", "트레이드", "FA", "은퇴", "캠프", "부상", "엔트리", "대표팀", "NPB", "마이너",
                     "승부조작", "돔구장", "등판", "타격", "투구", "억원", "억 ", "프로", "유니폼"]

_SURNAMES = set("김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허유남심노하곽성차주우구민진나지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모")
_JOSA = re.compile(r"(은|는|이|가|을|를|의|에|도|와|과|로|만)$")


def player_names(titles: list[str]) -> set[str]:
    """언론사에서 직접 모은 야구 기사 제목에 2번 이상 나온 세 글자 이름(성씨로 시작)을 선수·감독 이름으로 본다."""
    from collections import Counter
    cnt: Counter = Counter()
    for t in titles:
        seen = set()
        for w in re.findall(r"[가-힣]{3,4}", t):
            w = _JOSA.sub("", w) if len(w) == 4 else w
            if len(w) == 3 and w[0] in _SURNAMES:
                seen.add(w)
        cnt.update(seen)
    return {w for w, c in cnt.items() if c >= 2}


LIST_EXTRA_WORDS = ["글러브", "타구", "일구회", "일본전", "포수", "투수", "타자", "내야수", "외야수", "불펜", "마운드"]


def is_baseball_list(title: str, names: set[str] | None = None) -> bool:
    """언론사 '야구' 목록 페이지에서 가져온 기사용. 목록 옆 '많이 본 뉴스' 등에 섞인 사회·연예 기사를 거른다.

    연예·화보·퀴즈·후원 소식이면 제외. 그 밖에는 제목에 야구 단어·구단명·아는 선수 이름·스포츠 단어·해외야구 단어 중
    하나라도 있어야 받는다.
    """
    if is_junk(title):
        return False
    if is_baseball(title, "") or is_overseas(title):
        return True
    if names and any(n in title for n in names):
        return True
    return any(w in title for w in SPORT_TITLE_WORDS + LIST_EXTRA_WORDS)


def is_baseball_strict(title: str, summary: str | None = "", source: str | None = None,
                       names: set[str] | None = None) -> bool:
    """네이버 검색 결과용. 회사 이름이 구단명과 같은 경제 기사, 묶음 브리핑, 야구를 스쳐 언급한 기사를 거른다.

    1) 제목에 야구 단어가 있으면 받음
    2) 경제·산업 브리핑 머리말, 다른 종목 단어가 제목에 있으면 버림
    3) 그 밖에는 소개글에 확실한 야구 단어가 있고, 아래 중 하나가 맞아야 받음
       - 스포츠 전문 매체 기사 / 제목에 구단명(계열사 이름 제외) / 제목에 아는 선수 이름 / 제목에 스포츠 단어
    """
    if any(w in title for w in NOT_BASEBALL) or is_junk(title):
        return False
    if any(w in title for w in BASEBALL_WORDS) or ("FA" in title and "억" in title) or is_overseas(title):
        return True
    if DIGEST.search(title) or any(w in title for w in OTHER_SPORTS) or re.search(r"FC|K리그|NBA|이스포츠", title):
        return False
    if not any(w in (summary or "") for w in STRONG_WORDS):
        return False
    if source in SPORTS_OUTLETS:
        return True
    plain = CORP.sub("", title)
    if [t for t in find_teams(plain, "") if t != "국가대표"]:
        return True
    if names and any(n in title for n in names):
        return True
    return any(w in plain for w in SPORT_TITLE_WORDS)


def is_baseball(title: str, summary: str | None = "") -> bool:
    """야구 단어가 있거나, 구단명이 있고 다른 종목 단어가 없으면 야구 기사로 본다."""
    t = text_of(title, summary)
    if any(w in t for w in BASEBALL_WORDS):
        return True
    teams = [x for x in find_teams(title, summary) if x != "국가대표"]
    return bool(teams) and not any(w in t for w in OTHER_SPORTS)


def find_teams(title: str, summary: str | None = "") -> list[str]:
    t = text_of(title, summary)
    for w in ("샌프란시스코 자이언츠", "요미우리 자이언츠", "지바 롯데", "지바롯데", "한신 타이거스", "세이부 라이온즈",
              "LA 에인절스", "텍사스 레인저스", "디트로이트 타이거스"):
        t = t.replace(w, "")
    found = []
    for team, words in TEAMS.items():
        for w in words:
            if len(w) <= 3 and w.isascii():
                if re.search(rf"(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])", t):
                    found.append(team)
                    break
            elif w in t:
                found.append(team)
                break
    if any(w in title for w in NATIONAL):  # 국가대표는 제목 기준
        found.append("국가대표")
    return found


PHOTO = re.compile(r"\[(포토|사진|화보|포토S|SS포토|스경포토|MK포토|엑's 숏터뷰)[^\]]*\]|\[포토\]|\[포토|포토\]|\[사진\]")


def is_photo(title: str) -> bool:
    return bool(PHOTO.search(title))


def find_category(title: str, summary: str | None = "") -> str:
    t = title  # 분류는 제목 기준이 더 정확함
    if is_photo(t):
        return "포토"
    for name, words in CATEGORIES:
        if any(w in t for w in words):
            return name
    return "기타"


def find_nature(title: str) -> str:
    if re.search(r"\[(오피셜|공식|공식발표)\]|공식 발표|공식발표|오피셜", title):
        return "공식발표"
    if "[단독" in title or "단독]" in title:
        return "단독"
    if re.search(r"(관심|영입설|협상|유력|임박|검토|할까|하나|\?)", title):
        return "취재·설"
    if re.search(r"(분석|칼럼|\[.*?(포커스|시선|기획)\])", title):
        return "분석"
    return "일반"


def importance(title: str, summary: str | None, teams: list[str]) -> tuple[int, list[str]]:
    t = title  # 중요도는 제목 기준 (소개글까지 보면 과하게 붙음)
    tags = []
    for name, must_any, also_any in IMPORTANT_RULES:
        if any(w in t for w in must_any) and (not also_any or any(w in t for w in also_any)):
            tags.append(name)
    if "한화" in teams:
        tags.append("한화이글스")
    if any(tag != "한화이글스" for tag in tags):
        return 2, tags
    if tags:
        return 1, tags
    return 0, tags


def classify(title: str, summary: str | None = "") -> dict:
    teams = find_teams(title, summary)
    level, tags = importance(title, summary, teams)
    category = find_category(title, summary)
    if is_overseas(title):
        kbo_in_title = [x for x in find_teams(title, "") if x != "국가대표"]
        if "해외" not in teams:
            teams = teams + ["해외"]
        if not kbo_in_title and "KBO" not in title and category != "포토":
            category = "해외야구"
            level, tags = (0, [])  # 해외 소식은 국내 '중요' 기준에서 뺌
    return {
        "teams": teams,
        "category": category,
        "nature": find_nature(title),
        "importance": level,
        "important_tags": tags,
    }
