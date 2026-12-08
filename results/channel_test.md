# 채널 수집 테스트 결과

- 실행 시각: 2026-12-08 11:01 (KST)
- 실행 위치: GitHub Actions 서버 (실제 자동 수집이 돌아갈 곳)

| 결과 | 분류 | 채널 | 방식 | HTTP | 기사 수 | 최신 기사 | 비고 |
|---|---|---|---|---|---|---|---|
| 가능 | 언론사 | 연합뉴스 (스포츠 RSS) | RSS | 200 | 120 | 2026-12-08 10:46 | 기자명 있음. 야구 관련 22건 |
| 가능 | 언론사 | 연합뉴스 (야구 목록) | HTML | 200 | 33 | - |  |
| 가능 | 언론사 | 뉴시스 (스포츠 RSS) | RSS | 200 | 59 | 2026-12-08 10:54 | 기자명 있음. 야구 관련 14건 |
| 내용 없음 | 언론사 | 뉴시스 (야구 목록) | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 내용 없음 | 언론사 | 뉴스1 (야구 목록) | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 접속 실패 | 언론사 | 뉴스1 (스포츠 RSS 추정) | RSS | - | - | - | ConnectionError: HTTPSConnectionPool(host='rss.news1.kr', port=443): Max retries exceeded with url: /rss/sports.xml (Caused by NameResolutionError("HTTPSConnection(host='rss.news1.kr', port=443): Fail |
| 가능 | 언론사 | OSEN (야구 목록) | HTML | 200 | 21 | - |  |
| 가능 | 언론사 | 스포츠조선 (야구 목록) | HTML | 200 | 20 | - |  |
| 주소 없음 | 언론사 | 스포츠조선 (RSS 추정) | RSS | 404 | - | - |  |
| 주소 없음 | 언론사 | SPOTV NEWS (전체 RSS) | RSS | 404 | - | - |  |
| 가능 | 언론사 | SPOTV NEWS (야구 목록) | HTML | 200 | 26 | - |  |
| 가능 | 언론사 | 엑스포츠뉴스 (야구 목록) | HTML | 200 | 24 | - |  |
| 서버 오류 | 언론사 | 일간스포츠 (전체 RSS) | RSS | 502 | - | - |  |
| 서버 오류 | 언론사 | 일간스포츠 (프로야구 목록) | HTML | 502 | - | - |  |
| 가능 | 언론사 | 스타뉴스 (야구 목록 추정) | HTML | 200 | 13 | - |  |
| 가능 | 언론사(추가) | 마이데일리 (KBO RSS) | RSS | 200 | 100 | 2026-12-08 10:51 | 기자명 있음. |
| 가능 | 언론사(추가) | 스포츠경향 (국내야구 RSS) | RSS | 200 | 30 | 2026-12-08 11:01 | 기자명 있음. |
| 사이트 규칙상 차단 | 공식 | KBO 공식 (뉴스 목록) | HTML | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 사이트 규칙상 차단 | 공식 | KBO 공식 (공지사항) | HTML | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 접근 거부 | 공식 | WBSC (RSS) | RSS | 403 | - | - |  |
| 내용 없음 | 구단 | 한화 이글스 홈페이지 | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 내용 없음 | 구단 | LG 트윈스 홈페이지 | HTML | 200 | 0 | - | 사이트가 빠뜨린 중간 인증서를 보완해서 접속(검증 유지) / 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 내용 없음 | 구단 | KT 위즈 홈페이지 | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 내용 없음 | 구단 | 삼성 라이온즈 홈페이지 | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 접근 거부 | 구단 | 두산 베어스 홈페이지 | HTML | 403 | - | - |  |
| 내용 없음 | 구단 | SSG 랜더스 홈페이지 | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 접근 거부 | 구단 | 롯데 자이언츠 홈페이지 | HTML | 403 | - | - |  |
| 접근 거부 | 구단 | NC 다이노스 홈페이지 | HTML | 403 | - | - |  |
| 내용 없음 | 구단 | KIA 타이거즈 홈페이지 | HTML | 200 | 0 | - | 기사 링크를 못 찾음 — 자바스크립트로 그리는 페이지이거나 주소/패턴이 틀렸을 수 있음 |
| 사이트 규칙상 차단 | 구단 | 키움 히어로즈 홈페이지 | HTML | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 사이트 규칙상 차단 | 유튜브 | 한화 Eagles TV (유튜브 RSS) | RSS | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 사이트 규칙상 차단 | SNS | 한화 인스타그램 (접근 확인용) | HTML | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 사이트 규칙상 차단 | 교차검증 | 구글뉴스 검색 RSS (한화이글스) | RSS | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 사이트 규칙상 차단 | 교차검증 | 구글뉴스 검색 RSS (KBO) | RSS | - | - | - | robots.txt가 자동 접근을 막음 (열지 않음) |
| 탐색 완료 | 주소탐색 | 스포츠서울 첫 화면 탐색 | DISCOVER | 200 | 2 | - |  |
| 탐색 완료 | 주소탐색 | 뉴스1 첫 화면 탐색 | DISCOVER | 200 | 5 | - |  |
| 탐색 완료 | 주소탐색 | 스포츠조선 첫 화면 탐색 | DISCOVER | 200 | 24 | - |  |
| 탐색 실패 | 주소탐색 | 일간스포츠 첫 화면 탐색 | DISCOVER | 502 | - | - |  |
| 탐색 완료 | 주소탐색 | 스타뉴스 첫 화면 탐색 | DISCOVER | 200 | 2 | - |  |
| 탐색 완료 | 주소탐색 | SPOTV NEWS 첫 화면 탐색 | DISCOVER | 200 | 14 | - |  |
| 건너뜀 | 교차검증 | 네이버 뉴스검색 API (한화이글스) | NAVER_API | - | - | - | 네이버 API 키 미설정 — 키를 넣으면 자동으로 테스트됨 |
| 건너뜀 | 교차검증 | 네이버 뉴스검색 API (프로야구) | NAVER_API | - | - | - | 네이버 API 키 미설정 — 키를 넣으면 자동으로 테스트됨 |
| 건너뜀 | 교차검증 | 네이버 뉴스검색 API (KBO FA 계약) | NAVER_API | - | - | - | 네이버 API 키 미설정 — 키를 넣으면 자동으로 테스트됨 |

## 주소 탐색 결과 (첫 화면에서 찾은 RSS·야구 메뉴)

**스포츠서울 첫 화면 탐색** (탐색 완료)
- RSS: 없음
- 야구 → https://www.sportsseoul.com/sports/baseball
- 야구 → https://vod.sportsseoul.com/ytBaseball

**뉴스1 첫 화면 탐색** (탐색 완료)
- RSS: 없음
-  → https://www.news1.kr/sports/baseball/6379481
-  → https://www.news1.kr/sports/baseball/6379437
- [뉴스1 PICK] '슈퍼스타' 김도영, 일구대상 수상 → https://www.news1.kr/sports/baseball/6378439
- 야구 → https://www.news1.kr/sports/baseball
- 해외야구 → https://www.news1.kr/sports/overseas-baseball

**스포츠조선 첫 화면 탐색** (탐색 완료)
- RSS: https://www.sportschosun.com/rss/index_all.htm
- RSS: https://www.sportschosun.com/rss/index_enter.htm
- RSS: https://www.sportschosun.com/rss/index_bs.htm
- RSS: https://www.sportschosun.com/rss/index_sc.htm
- RSS: https://www.sportschosun.com/rss/index_bb.htm
- RSS: https://www.sportschosun.com/rss/index_vb.htm
- RSS: https://www.sportschosun.com/rss/index_gf.htm
- RSS: https://www.sportschosun.com/rss/index_other.htm
- RSS: https://www.sportschosun.com/rss/index_life.htm
- 야구 → https://www.sportschosun.com/baseball/
-  → https://www.sportschosun.com/baseball/2026-12-08/202612080100047540003526
- '김도영 잡은 역사적 1구' 짧지만 강력했던 임팩트,  → https://www.sportschosun.com/baseball/2026-12-08/202612080100046920003491
- '韓 야구 걱정 늘었다' 최정 김하성 KK, 日 160 → https://www.sportschosun.com/baseball/2026-12-08/202612080100046940003492
-  → https://www.sportschosun.com/baseball/2026-12-07/202612080100046380003457
-  → https://www.sportschosun.com/baseball/2026-12-08/202612080100048570003631
- '내부 단속 끝' 삼성, 원태인 이어 전병우와 4년 1 → https://www.sportschosun.com/baseball/2026-12-08/202612080100048490003626
- 스쿠벌 떠난 다저스, 새 에이스는 오타니-야마모토 아닌 → https://www.sportschosun.com/baseball/2026-12-08/202612080100048010003599
- 읽다 울컥하는 품격 작별! "일본에서도 삼성 응원할 것 → https://www.sportschosun.com/baseball/2026-12-08/202612080100047890003591
- 초대박! "선수 전성기는 짧다" 日 FA 자격 취득 ' → https://www.sportschosun.com/baseball/2026-12-08/202612080100047070003500
-  → https://www.sportschosun.com/baseball/2026-12-07/202612070100046780003480
-  → https://www.sportschosun.com/baseball/2026-12-08/202612080100048260003613
- 프로야구 → https://www.sportschosun.com/baseball/?action=kbo
- 아마야구 → https://www.sportschosun.com/baseball/?action=kbaseball
- MLB → https://www.sportschosun.com/baseball/?action=mlb

**일간스포츠 첫 화면 탐색** (탐색 실패)
- RSS: 없음

**스타뉴스 첫 화면 탐색** (탐색 완료)
- RSS: 없음
- 스포츠 야구 → https://www.starnewskorea.com/sports/2026/12/08/2026120722521925514
- 스포츠 → https://www.starnewskorea.com/sports/baseball

**SPOTV NEWS 첫 화면 탐색** (탐색 완료)
- RSS: 없음
- 야구 → https://www.spotvnews.co.kr/news/articleList.html?sc_section_code=S1N2&view_type=sm
- 해외야구 → https://www.spotvnews.co.kr/news/articleList.html?sc_section_code=S1N3&view_type=sm
- KBO → https://www.spotvnews.co.kr/news/articleList.html?sc_sub_section_code=S2N80&view_type=sm
- 아마야구 → https://www.spotvnews.co.kr/news/articleList.html?sc_sub_section_code=S2N81&view_type=sm
- 야구일반 → https://www.spotvnews.co.kr/news/articleList.html?sc_sub_section_code=S2N96&view_type=sm
- 일본야구 → https://www.spotvnews.co.kr/news/articleList.html?sc_sub_section_code=S2N79&view_type=sm
- 고교야구 → https://www.spotvnews.co.kr/search?q=%EA%B3%A0%EA%B5%90%EC%95%BC%EA%B5%AC
- KBO [오피셜] 삼성 또 FA 선수 잡았다! 전병우와 → https://www.spotvnews.co.kr/news/articleView.html?idxno=1024103
- KBO 삼성 KS 우승 주역 마침내 결혼…국가대표 신부 → https://www.spotvnews.co.kr/news/articleView.html?idxno=1024013
- KBO 김도영 상 받는데 KIA 단장이 시상식 불참…그 → https://www.spotvnews.co.kr/news/articleView.html?idxno=1024054
- KBO '초대형 트레이드로 KIA행' 불펜 기대주는 2 → https://www.spotvnews.co.kr/news/articleView.html?idxno=1023876
- KBO '홈런→홈런→홈런' 작년엔 우승하더니… 롯데 7 → https://www.spotvnews.co.kr/news/articleView.html?idxno=1023868
- KBO '195억 계약' 원태인이 쏜다! 후배들 위해  → https://www.spotvnews.co.kr/news/articleView.html?idxno=1024042
- KBO 폰세의 재림인가…한화 154km 새 외국인 에이 → https://www.spotvnews.co.kr/news/articleView.html?idxno=1023789


## 기사 제목 샘플 (상위 3개)

**연합뉴스 (스포츠 RSS)**
- 프로야구 삼성, FA 내야수 전병우와 4년 최대 총액 14억원 계약
- 여자농구 올스타 팬 투표 9일 시작…이이지마 2년 연속 1위 도전
- '대충 봐도 머리에 남는 삼성 라이온즈 상식' 출간

**연합뉴스 (야구 목록)**
- 프로야구 삼성, FA 내야수 전병우와 4년 최대 총액 14억원 계약
- '대충 봐도 머리에 남는 삼성 라이온즈 상식' 출간
- 다루빗슈 복귀하면 내년 MLB 일본 선수 역대 최다 19명 활약

**뉴시스 (스포츠 RSS)**
- 프로축구 K리그, 최초 커스텀 공인구 발표…2027시즌부터 활용
- "유럽도 가능"…K리그 명장들이 유망주들에게 전한 진심
- 프로야구 삼성, 내부 FA 전병우 잡았다…4년 최대 14억원에 계약

**OSEN (야구 목록)**
- ‘화끈하게 집안 단속’ KIA, 전상현 이어 김태군도 잡았다…3년 총액 25억원 “은퇴하는 날까지 최선 다하
- 한화 팬들은 '14승 에이스' 잊은 적 없다…몇 번이고 무너져도 다시 일어서는 이유 "공 하나라도, 그냥 다
- ML 파업인데 못 기다렸을까, 왜 LG는 ‘ERA 4점대, 11패’ 외인 투수와 재계약했을까 [OSEN=한용

**스포츠조선 (야구 목록)**
- KS 우승 찍고 떠난 페덱, KBO·NPB는 발판일 뿐?…美 매체 "제구력 여전, 빅리그 유턴할 수도"
- '유혹'에 빠질라... '직장폐쇄'에 오프시즌 도핑마저 중지. 몰래 약물할까
- [공식발표] '내부 단속 끝' 삼성, 원태인 이어 전병우와 4년 14억원 계약…"삼성 왔을 때만 해도 FA할

**SPOTV NEWS (야구 목록)**
- [오피셜] 삼성 또 FA 선수 잡았다! 전병우와 4년 최대 14억 계약…"원소속팀 잔류 너무 기뻐" [스포티
- "내가 어딜 가겠나, KIA밖에 없다" 김도영+정해영이 잡아달라 애원…김태군 "또 우승하겠다" [스포티비뉴스
- 삼성 KS 우승 주역 마침내 결혼…국가대표 신부와 2년 열애 끝에 백년가약 "누구보다 내 생활을 잘 이해하는

**엑스포츠뉴스 (야구 목록)**
- '와' 한화, 36년 만에 새 역사 쓰나? 신인왕 포수 8일 GG 동반 수상 도전→'양강' 15년 독재 체제
- "오면 좋죠" KIA 슈퍼스타의 공개 구애…"창기 형과 같이 야구해보고 싶어요" [청담동 현장] 2026.1
- '3년 25억 쾅' KIA와 동행 이어가는 베테랑 안방마님…"너무 홀가분합니다" [인터뷰] 2026.12.0

**스타뉴스 (야구 목록 추정)**
- 01 [오피셜] '드디어 전격 발표!' KIA 총액 81억 'FA 계약+비FA 신기록' 하루에 2건 공식발표
- 02 "안녕하세요 구자욱입니다" 삼성 아닌 SSG 소속으로 마침내 입 열었다! 이종열 단장·박진만 감독도 축
- "같이 야구도 해보고 싶다" 45홈런 MVP 김도영도 바라는 FA 홍창기 KIA행, 출루왕에게 배우고 싶은 

**마이데일리 (KBO RSS)**
- [공식 발표] 전병우, 삼성과 4년 총액 14억원에 FA 계약 체결! "삼성서 계속 뛸 수 있어 너무 기뻐"
- “(박)찬호 형 어려운 타구 잘 잡고 쉬운 타구 실수한다고 하는데…” 김도영의 유격수 롤모델은 황소개구리라고
- '운명의 장난인가' 최형우 영입 정확히 1년 뒤 구자욱이 떠났다, KIA 느낀 GG 아이러니 삼성도 느낄까

**스포츠경향 (국내야구 RSS)**
- 최형우 100억→구자욱 308억, 10년 만에 3배 폭발한 FA 계약 규모에도 칼 겨누지 못하는 샐러리캡의 
- [오피셜]전병우, 삼성 남는다…‘4년 14억원’ FA 계약
- 락아웃 ML발 ‘로또 외인’ 없었다?…LG가 톨허스트를 다시 잡은 이유

