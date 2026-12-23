-- 단지별 커뮤니티 게시판 (Supabase / Postgres) — 2026-12-23
-- Supabase 대시보드 → SQL Editor에 통째로 붙여 실행. 다시 실행해도 되게 if not exists·or replace.
-- 회원: Supabase Auth(이메일+비밀번호, 나중에 카카오 추가 — 같은 이메일은 자동으로 한 회원)
-- 읽기는 누구나(숨김 제외), 쓰기·수정·삭제는 로그인한 본인, 관리자(board_admins)는 모두 숨김/삭제 가능.
-- 신고 3건이면 글·댓글이 자동으로 숨겨짐.

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  nick text not null unique check (char_length(nick) between 2 and 12 and nick ~ '^[가-힣A-Za-z0-9_]+$'),
  agreed_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create table if not exists public.board_admins (user_id uuid primary key references auth.users(id) on delete cascade);

create table if not exists public.posts (
  id bigint generated always as identity primary key,
  k text not null check (char_length(k) between 3 and 120),          -- 종류|시군구코드|동 지번|단지명 (지도 단지 키)
  kn text not null check (char_length(kn) between 1 and 60),         -- 단지 이름(목록 표시용)
  cat text not null default 'free' check (cat in ('free','qna','visit','info')),
  title text not null check (char_length(title) between 2 and 60),
  body text not null check (char_length(body) between 2 and 3000),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  nick text not null,
  ncomm int not null default 0,
  reports int not null default 0,
  hidden boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);
create index if not exists posts_k on public.posts (k, created_at desc);

create table if not exists public.comments (
  id bigint generated always as identity primary key,
  post_id bigint not null references public.posts(id) on delete cascade,
  body text not null check (char_length(body) between 1 and 1000),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  nick text not null,
  reports int not null default 0,
  hidden boolean not null default false,
  created_at timestamptz not null default now()
);
create index if not exists comments_post on public.comments (post_id, created_at);

create table if not exists public.reports (
  id bigint generated always as identity primary key,
  post_id bigint references public.posts(id) on delete cascade,
  comment_id bigint references public.comments(id) on delete cascade,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  reason text check (char_length(reason) <= 200),
  created_at timestamptz not null default now(),
  unique (post_id, comment_id, user_id)
);

create or replace function public.is_board_admin() returns boolean language sql stable security definer set search_path = public as
$$ select exists (select 1 from board_admins where user_id = auth.uid()) $$;

-- 글·댓글 쓸 때 닉네임은 프로필에서 채움(남의 닉네임 사칭 막기), 댓글 수 맞추기, 신고 3건이면 숨김
create or replace function public.board_fill_nick() returns trigger language plpgsql security definer set search_path = public as $$
begin
  select nick into new.nick from profiles where id = auth.uid();
  if new.nick is null then raise exception '닉네임을 먼저 정하세요'; end if;
  new.user_id := auth.uid();
  return new;
end $$;
drop trigger if exists posts_nick on public.posts;
create trigger posts_nick before insert on public.posts for each row execute function public.board_fill_nick();
drop trigger if exists comments_nick on public.comments;
create trigger comments_nick before insert on public.comments for each row execute function public.board_fill_nick();

create or replace function public.board_ncomm() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update posts set ncomm = (select count(*) from comments where post_id = coalesce(new.post_id, old.post_id) and not hidden)
   where id = coalesce(new.post_id, old.post_id);
  return null;
end $$;
drop trigger if exists comments_count on public.comments;
create trigger comments_count after insert or update or delete on public.comments for each row execute function public.board_ncomm();

create or replace function public.board_report() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.comment_id is not null then
    update comments set reports = reports + 1, hidden = hidden or reports + 1 >= 3 where id = new.comment_id;
  elsif new.post_id is not null then
    update posts set reports = reports + 1, hidden = hidden or reports + 1 >= 3 where id = new.post_id;
  end if;
  return null;
end $$;
drop trigger if exists reports_apply on public.reports;
create trigger reports_apply after insert on public.reports for each row execute function public.board_report();

-- 수정 시: 본인은 제목·본문·분류만, hidden/reports는 관리자만
create or replace function public.board_guard_update() returns trigger language plpgsql security definer set search_path = public as $$
begin
  -- 신고·댓글 수 트리거가 고치는 경우(pg_trigger_depth()>1)는 그대로 둠
  if pg_trigger_depth() > 1 then return new; end if;
  new.ncomm := old.ncomm; new.user_id := old.user_id; new.nick := old.nick; new.k := old.k; new.kn := old.kn; new.created_at := old.created_at;
  if not is_board_admin() then new.hidden := old.hidden; new.reports := old.reports; end if;
  new.updated_at := now();
  return new;
end $$;
drop trigger if exists posts_guard on public.posts;
create trigger posts_guard before update on public.posts for each row execute function public.board_guard_update();

alter table public.profiles enable row level security;
alter table public.posts enable row level security;
alter table public.comments enable row level security;
alter table public.reports enable row level security;
alter table public.board_admins enable row level security;

drop policy if exists p_read on public.profiles; create policy p_read on public.profiles for select using (true);
drop policy if exists p_ins on public.profiles; create policy p_ins on public.profiles for insert with check (id = auth.uid());
drop policy if exists p_upd on public.profiles; create policy p_upd on public.profiles for update using (id = auth.uid());

drop policy if exists po_read on public.posts; create policy po_read on public.posts for select using (not hidden or user_id = auth.uid() or is_board_admin());
drop policy if exists po_ins on public.posts; create policy po_ins on public.posts for insert with check (auth.uid() is not null);
drop policy if exists po_upd on public.posts; create policy po_upd on public.posts for update using (user_id = auth.uid() or is_board_admin());
drop policy if exists po_del on public.posts; create policy po_del on public.posts for delete using (user_id = auth.uid() or is_board_admin());

drop policy if exists c_read on public.comments; create policy c_read on public.comments for select using (not hidden or user_id = auth.uid() or is_board_admin());
drop policy if exists c_ins on public.comments; create policy c_ins on public.comments for insert with check (auth.uid() is not null);
drop policy if exists c_upd on public.comments; create policy c_upd on public.comments for update using (is_board_admin());
drop policy if exists c_del on public.comments; create policy c_del on public.comments for delete using (user_id = auth.uid() or is_board_admin());

drop policy if exists r_ins on public.reports; create policy r_ins on public.reports for insert with check (auth.uid() is not null);
drop policy if exists r_read on public.reports; create policy r_read on public.reports for select using (is_board_admin());
drop policy if exists a_read on public.board_admins; create policy a_read on public.board_admins for select using (user_id = auth.uid());

-- API 권한(프로젝트 설정에서 '새 표 API 자동 허용'을 껐으므로 직접 줌). 실제로 무엇을 할 수 있는지는 위 RLS가 정함
grant usage on schema public to anon, authenticated;
grant select on public.profiles, public.posts, public.comments to anon, authenticated;
grant insert, update on public.profiles to authenticated;
grant insert, update, delete on public.posts, public.comments to authenticated;
grant insert, select on public.reports to authenticated;
grant select on public.board_admins to authenticated;
grant execute on function public.is_board_admin() to anon, authenticated;

-- 관리자 지정(범님 가입 후 한 번): insert into public.board_admins select id from auth.users where email = '○○';
