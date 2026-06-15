-- ============================================================
-- 校园表白墙 - Supabase 数据库 Schema
-- 在 Supabase SQL Editor 中全选执行
-- ============================================================

-- 启用 UUID 扩展
create extension if not exists "uuid-ossp";

-- ============================================================
-- 1. 用户表 users
-- ============================================================
create table if not exists public.users (
  id          text primary key default uuid_generate_v4()::text,
  openid      text unique,
  unionid     text,
  nickname    text,
  avatar      text default '/default-avatar.png',
  gender      smallint default 0,
  bio         text,
  college     text,
  grade       text,
  is_blocked  boolean default false,
  created_at  text default (now()::text)
);
create index if not exists idx_users_openid on public.users(openid);

-- ============================================================
-- 2. 帖子表 posts
-- ============================================================
create table if not exists public.posts (
  id           text primary key default uuid_generate_v4()::text,
  author_id    text not null references public.users(id) on delete cascade,
  content      text not null,
  media_urls   jsonb default '[]'::jsonb,
  type         text not null,
  tags         jsonb default '[]'::jsonb,
  is_anonymous boolean default false,
  like_count   integer default 0,
  comments     jsonb default '[]'::jsonb,
  status       smallint default 0,
  created_at   text default (now()::text)
);
create index if not exists idx_posts_author_id  on public.posts(author_id);
create index if not exists idx_posts_created_at on public.posts(created_at desc);
create index if not exists idx_posts_type       on public.posts(type);

-- ============================================================
-- 3. 点赞表 likes（联合唯一）
-- ============================================================
create table if not exists public.likes (
  id         text primary key default uuid_generate_v4()::text,
  user_id    text not null references public.users(id) on delete cascade,
  post_id    text not null references public.posts(id) on delete cascade,
  created_at text default (now()::text),
  unique(user_id, post_id)
);
create index if not exists idx_likes_user_id on public.likes(user_id);
create index if not exists idx_likes_post_id on public.likes(post_id);

-- ============================================================
-- 4. 私聊消息 messages
-- ============================================================
create table if not exists public.messages (
  id          text primary key default uuid_generate_v4()::text,
  sender_id   text not null references public.users(id) on delete cascade,
  receiver_id text not null references public.users(id) on delete cascade,
  content     text not null,
  msg_type    text default 'text',
  is_read     boolean default false,
  created_at  text default (now()::text)
);
create index if not exists idx_messages_sender   on public.messages(sender_id, created_at desc);
create index if not exists idx_messages_receiver on public.messages(receiver_id, created_at desc);

-- ============================================================
-- 5. AI 会话表 chat_sessions（用于 ai-chat 历史持久化）
-- ============================================================
create table if not exists public.chat_sessions (
  id         text primary key,                 -- sessionId 由前端生成
  user_id    text references public.users(id) on delete cascade,
  title      text default '新会话',
  messages   jsonb default '[]'::jsonb,        -- [{role, content, ts}]
  created_at text default (now()::text),
  updated_at text default (now()::text)
);
create index if not exists idx_chat_sessions_user on public.chat_sessions(user_id, updated_at desc);

-- ============================================================
-- 6. RLS 行级安全策略
--    后端用 service_role key 绕过 RLS；anon key 默认全开只读
-- ============================================================
alter table public.users        enable row level security;
alter table public.posts        enable row level security;
alter table public.likes        enable row level security;
alter table public.messages     enable row level security;
alter table public.chat_sessions enable row level security;

-- 允许 anon 角色（前端 anon key）只读访问
create policy "anon read users"        on public.users        for select using (true);
create policy "anon read posts"        on public.posts        for select using (true);
create policy "anon read likes"        on public.likes        for select using (true);
create policy "anon read messages"     on public.messages     for select using (true);
create policy "anon read chat_sessions" on public.chat_sessions for select using (true);

-- service_role 会自动 bypass RLS，不需额外策略

-- ============================================================
-- 完成
-- ============================================================
select 'schema ready' as status;
