-- KBO 뉴스 수집 사이트 데이터베이스 구조
-- Supabase > SQL Editor 에 전체를 붙여 넣고 Run 하면 됩니다. 여러 번 실행해도 안전합니다.

-- 1) 이슈: 같은 사건을 다룬 기사 묶음
create table if not exists public.issues (
  id            bigint generated always as identity primary key,
  title         text not null,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  post_status   text not null default '미확인',
  blog_url      text,
  is_favorite   boolean not null default false
);

-- 2) 기사
create table if not exists public.articles (
  id              bigint generated always as identity primary key,
  url             text not null unique,          -- 원문 주소 (같은 주소는 한 번만 저장)
  title           text not null,
  source          text not null,                 -- 언론사 / 출처
  channel_id      text not null,                 -- 어느 수집 채널에서 처음 잡혔는지
  author          text,                          -- 기자명 (확인 가능한 경우)
  published_at    timestamptz,                   -- 최초 발행 시각
  first_seen_at   timestamptz not null default now(),  -- 최초 수집 시각
  teams           text[] not null default '{}',  -- 관련 구단
  players         text[] not null default '{}',  -- 관련 선수 (추후)
  category        text,                          -- 뉴스 분류 (계약·영입 / 트레이드 / 경기 ...)
  nature          text,                          -- 공식발표 / 단독 / 취재·설 / 분석 / 일반
  summary         text,                          -- 짧은 소개글 (본문 아님)
  importance      smallint not null default 0,   -- 0 일반, 1 관심, 2 중요
  important_tags  text[] not null default '{}',  -- 중요로 본 이유
  post_status     text not null default '미확인',  -- 미확인/확인 완료/포스팅 후보/작성 예정/작성 중/발행 완료/포스팅 제외
  blog_url        text,
  is_favorite     boolean not null default false,
  issue_id        bigint references public.issues(id) on delete set null,
  updated_at      timestamptz not null default now()
);
create index if not exists articles_published_idx on public.articles (coalesce(published_at, first_seen_at) desc);
create index if not exists articles_first_seen_idx on public.articles (first_seen_at desc);
create index if not exists articles_teams_idx on public.articles using gin (teams);
create index if not exists articles_status_idx on public.articles (post_status);
create index if not exists articles_issue_idx on public.articles (issue_id);

-- 3) 수집 채널 목록
create table if not exists public.channels (
  id        text primary key,
  name      text not null,
  grp       text,
  type      text not null,
  url       text,
  enabled   boolean not null default true
);

-- 4) 채널별 수집 기록 (매 실행마다 한 줄)
create table if not exists public.channel_runs (
  id            bigint generated always as identity primary key,
  channel_id    text not null references public.channels(id) on delete cascade,
  run_at        timestamptz not null default now(),
  status        text not null,           -- 성공 / 실패 / 접근불가
  http_status   int,
  found_count   int not null default 0,  -- 목록에서 본 기사 수
  new_count     int not null default 0,  -- 새로 저장된 기사 수
  error         text,
  retried       boolean not null default false,
  duration_sec  real
);
create index if not exists channel_runs_channel_idx on public.channel_runs (channel_id, run_at desc);

-- 5) 채널 상태 요약 (화면의 '수집 상태' 페이지용)
create or replace view public.channel_status as
with last_run as (
  select distinct on (channel_id) channel_id, run_at, status, http_status, error, new_count, retried
  from public.channel_runs order by channel_id, run_at desc
),
last_ok as (
  select channel_id, max(run_at) as last_success_at
  from public.channel_runs where status = '성공' group by channel_id
),
fails as (
  select r.channel_id, count(*) as consecutive_failures
  from public.channel_runs r
  left join last_ok o on o.channel_id = r.channel_id
  where r.status <> '성공' and (o.last_success_at is null or r.run_at > o.last_success_at)
  group by r.channel_id
),
last_new as (
  select channel_id, max(first_seen_at) as last_new_article_at, count(*) as total_articles
  from public.articles group by channel_id
)
select c.id as channel_id, c.name, c.grp, c.type, c.enabled,
       lr.run_at as last_run_at, lo.last_success_at, lr.status as last_status,
       lr.http_status, lr.error as last_error, lr.new_count as last_new_count, lr.retried as last_retried,
       coalesce(f.consecutive_failures, 0) as consecutive_failures,
       ln.last_new_article_at, coalesce(ln.total_articles, 0) as total_articles,
       case
         when coalesce(f.consecutive_failures, 0) >= 3 then '경고: 연속 실패'
         when lo.last_success_at is null then '경고: 성공 기록 없음'
         when ln.last_new_article_at is null or ln.last_new_article_at < now() - interval '24 hours' then '주의: 24시간 신규 없음'
         else '정상'
       end as health
from public.channels c
left join last_run lr on lr.channel_id = c.id
left join last_ok lo on lo.channel_id = c.id
left join fails f on f.channel_id = c.id
left join last_new ln on ln.channel_id = c.id;

-- 6) 보안: 모든 표는 기본 잠금(RLS). 수집 프로그램(비밀 열쇠)만 접근.
alter table public.issues        enable row level security;
alter table public.articles      enable row level security;
alter table public.channels      enable row level security;
alter table public.channel_runs  enable row level security;
alter view  public.channel_status set (security_invoker = true);

grant usage on schema public to service_role;
grant select, insert, update, delete on public.issues, public.articles, public.channels, public.channel_runs to service_role;
grant select on public.channel_status to service_role;
grant usage, select on all sequences in schema public to service_role;
