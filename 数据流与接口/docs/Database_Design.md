# 智能校园表白墙 - 数据库设计

| 文档版本 | 日期         | 更新说明                |
| ---- | ---------- | ------------------- |
| V1.0 | 2026-05-31 | 初始版本                |
| V2.0 | 2026-05-31 | 按核心需求重新设计，简化结构      |
| V3.0 | 2026-05-31 | 精简为4张表，适合课程项目       |
| V4.0 | 2026-05-31 | 新增收藏、通知、举报功能，修复字段问题 |
| V5.0 | 2026-05-31 | 按阶段划分核心/扩展功能，P0仅4张表 |

***

## 主要决策与改动

| # | 决策         | 理由                                           |
| - | ---------- | -------------------------------------------- |
| 1 | 评论内嵌posts表 | JSONB存储避免多表JOIN，读取帖子时直接包含评论，减少查询复杂度          |
| 2 | 删减冗余字段     | 删除comment\_count和view\_count，前者由前端计算，后者非核心指标 |
| 3 | 分阶段实现      | P0仅4张核心表，降低初期开发复杂度，按需扩展P1/P2                 |
| 4 | 举报与通知独立    | 举报记录需长期留存用于审计，通知需实时推送，职责分离                   |

***

## 一、阶段划分

| 阶段        | 说明            | 表数量 | 包含功能              |
| --------- | ------------- | --- | ----------------- |
| **P0 核心** | 必须有才能跑起来的最小集合 | 4张  | 用户注册、帖子发布、点赞互动、私聊 |
| **P1 重要** | 社区健康必需        | 2张  | 消息通知、举报审核         |
| **P2 扩展** | 提升体验          | 1张  | 收藏功能              |

**设计原则**：先跑通 P0，后续按需扩展。

***

## 二、P0 核心阶段（4张表）

### 决策说明

| 决策         | 理由                             |
| ---------- | ------------------------------ |
| 评论内嵌posts表 | JSONB存储，避免多表JOIN，读取单个帖子时直接包含评论 |
| 点赞独立表      | 需要唯一约束防止重复点赞，与posts解耦利于扩展      |
| 聊天消息独立     | 消息量大增长快，与帖子分离存储便于分表            |

***

### 2.1 users（用户表）

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 微信授权
    openid VARCHAR(64) UNIQUE NOT NULL,
    unionid VARCHAR(64),

    -- 基本信息
    nickname VARCHAR(32),
    avatar VARCHAR(255) DEFAULT '/default-avatar.png',
    gender SMALLINT CHECK (gender IN (0, 1, 2)),
    bio VARCHAR(160),

    -- 校园信息
    college VARCHAR(64),
    grade VARCHAR(16),

    -- 状态
    is_blocked BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_users_openid ON users(openid);
CREATE INDEX idx_users_college ON users(college);
CREATE INDEX idx_users_created_at ON users(created_at DESC);
```

**字段说明**：

| 字段名         | 类型           | 约束                       | 说明              |
| ----------- | ------------ | ------------------------ | --------------- |
| id          | UUID         | **PK**                   | 主键              |
| openid      | VARCHAR(64)  | **UNIQUE**, **NOT NULL** | 微信OpenID，登录凭证   |
| unionid     | VARCHAR(64)  | -                        | 微信UnionID       |
| nickname    | VARCHAR(32)  | -                        | 昵称              |
| avatar      | VARCHAR(255) | DEFAULT                  | 头像URL           |
| gender      | SMALLINT     | CHECK                    | 性别：0-未知，1-男，2-女 |
| bio         | VARCHAR(160) | -                        | 个性签名            |
| college     | VARCHAR(64)  | -                        | 学院              |
| grade       | VARCHAR(16)  | -                        | 年级              |
| is\_blocked | BOOLEAN      | DEFAULT FALSE            | 是否被封禁           |
| created\_at | TIMESTAMPTZ  | DEFAULT NOW()            | 创建时间            |

***

### 2.2 posts（帖子表）

**特点**：评论以JSONB格式存储在同一张表中

```sql
CREATE TABLE posts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 外键：作者
    author_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- 内容
    content TEXT NOT NULL CHECK (char_length(content) BETWEEN 1 AND 2000),
    media_urls JSONB DEFAULT '[]',

    -- 分类与标签
    type VARCHAR(16) NOT NULL CHECK (type IN (
        'confession', 'vent', 'help', 'share', 'lost', 'activity', 'hot', 'other'
    )),
    tags TEXT[] DEFAULT '{}',
    is_anonymous BOOLEAN DEFAULT FALSE,

    -- 计数
    like_count INTEGER DEFAULT 0,

    -- 评论（JSONB格式）
    comments JSONB DEFAULT '[]',

    -- 状态
    status SMALLINT DEFAULT 0 CHECK (status IN (0, 1, 2)),
    -- 状态：0-待审核，1-已发布，2-已删除

    -- 时间戳
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_posts_author ON posts(author_id);
CREATE INDEX idx_posts_type ON posts(type);
CREATE INDEX idx_posts_status ON posts(status) WHERE status = 1;
CREATE INDEX idx_posts_created_at ON posts(created_at DESC);
CREATE INDEX idx_posts_tags ON posts USING GIN(tags);

-- 全文搜索
ALTER TABLE posts ADD COLUMN search_vector tsvector;
CREATE INDEX idx_posts_search ON posts USING GIN(search_vector);

CREATE OR REPLACE FUNCTION posts_search_vector_update()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector := to_tsvector('chinese', COALESCE(NEW.content, ''));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_posts_search
BEFORE INSERT OR UPDATE ON posts
FOR EACH ROW EXECUTE FUNCTION posts_search_vector_update();
```

**字段说明**：

| 字段名           | 类型          | 约束                             | 说明                     |
| ------------- | ----------- | ------------------------------ | ---------------------- |
| id            | UUID        | **PK**                         | 主键                     |
| author\_id    | UUID        | **FK→users(id)**, **NOT NULL** | 作者ID                   |
| content       | TEXT        | **NOT NULL**, LENGTH 1-2000    | 正文内容                   |
| media\_urls   | JSONB       | DEFAULT '\[]'                  | 媒体URL数组：\[{type, url}] |
| type          | VARCHAR(16) | **NOT NULL**                   | 帖子类型                   |
| tags          | TEXT\[]     | DEFAULT '{}'                   | 标签数组                   |
| is\_anonymous | BOOLEAN     | DEFAULT FALSE                  | 是否匿名                   |
| like\_count   | INTEGER     | DEFAULT 0                      | 点赞数（冗余字段）              |
| comments      | JSONB       | DEFAULT '\[]'                  | 评论列表                   |
| status        | SMALLINT    | DEFAULT 0                      | 状态：0待审核/1已发布/2已删除      |
| created\_at   | TIMESTAMPTZ | DEFAULT NOW()                  | 创建时间                   |

**注意**：`like_count` 为冗余字段，由 likes 表触发器同步；评论数由前端用 `jsonb_array_length(comments)` 计算。

**comments字段结构**：

```json
[
  {
    "id": "评论UUID",
    "user_id": "用户UUID",
    "nickname": "小明",
    "content": "写的真好",
    "parent_id": null,
    "created_at": "2026-05-31T10:00:00Z"
  }
]
```

| 字段          | 说明               |
| ----------- | ---------------- |
| id          | 评论UUID（唯一标识）     |
| user\_id    | 评论者用户ID          |
| nickname    | 评论者昵称（冗余避免查询）    |
| content     | 评论内容             |
| parent\_id  | 父评论ID，null表示一级评论 |
| created\_at | 评论时间             |

***

### 2.3 likes（点赞表）

```sql
CREATE TABLE likes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 外键：用户
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    -- 外键：帖子
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,

    -- 时间戳
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- 唯一约束：同一用户对同一帖子只能点赞一次
    CONSTRAINT unique_user_post_like UNIQUE (user_id, post_id)
);

CREATE INDEX idx_likes_user ON likes(user_id);
CREATE INDEX idx_likes_post ON likes(post_id);

-- 触发器：更新帖子的点赞数
CREATE OR REPLACE FUNCTION update_post_like_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE posts SET like_count = like_count + 1 WHERE id = NEW.post_id;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE posts SET like_count = like_count - 1 WHERE id = OLD.post_id;
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_like_count
AFTER INSERT OR DELETE ON likes
FOR EACH ROW EXECUTE FUNCTION update_post_like_count();
```

**字段说明**：

| 字段名         | 类型          | 约束                             | 说明      |
| ----------- | ----------- | ------------------------------ | ------- |
| id          | UUID        | **PK**                         | 主键      |
| user\_id    | UUID        | **FK→users(id)**, **NOT NULL** | 点赞用户ID  |
| post\_id    | UUID        | **FK→posts(id)**, **NOT NULL** | 被点赞帖子ID |
| created\_at | TIMESTAMPTZ | DEFAULT NOW()                  | 点赞时间    |

**约束**：同一用户对同一帖子只能点赞一次。

***

### 2.4 messages（聊天消息表）

```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 外键：发送方
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    -- 外键：接收方
    receiver_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- 内容
    content TEXT NOT NULL CHECK (char_length(content) BETWEEN 1 AND 1000),
    msg_type VARCHAR(16) DEFAULT 'text' CHECK (msg_type IN ('text', 'image', 'system')),

    -- 已读状态
    is_read BOOLEAN DEFAULT FALSE,

    -- 时间戳
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_messages_sender ON messages(sender_id);
CREATE INDEX idx_messages_receiver ON messages(receiver_id);
CREATE INDEX idx_messages_pair ON messages(sender_id, receiver_id);
CREATE INDEX idx_messages_created ON messages(created_at DESC);
CREATE INDEX idx_messages_unread ON messages(receiver_id, is_read) WHERE is_read = FALSE;
```

**字段说明**：

| 字段名          | 类型          | 约束                             | 说明                     |
| ------------ | ----------- | ------------------------------ | ---------------------- |
| id           | UUID        | **PK**                         | 主键                     |
| sender\_id   | UUID        | **FK→users(id)**, **NOT NULL** | 发送方用户ID                |
| receiver\_id | UUID        | **FK→users(id)**, **NOT NULL** | 接收方用户ID                |
| content      | TEXT        | **NOT NULL**, LENGTH 1-1000    | 消息内容                   |
| msg\_type    | VARCHAR(16) | DEFAULT 'text'                 | 消息类型：text/image/system |
| is\_read     | BOOLEAN     | DEFAULT FALSE                  | 是否已读                   |
| created\_at  | TIMESTAMPTZ | DEFAULT NOW()                  | 发送时间                   |

***

## 三、P1 重要阶段（扩展表）

### 3.1 notifications（消息通知表）

```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 外键：接收用户
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- 通知类型
    type VARCHAR(16) NOT NULL CHECK (type IN ('comment', 'like', 'system')),

    -- 关联资源
    resource_type VARCHAR(16) CHECK (resource_type IN ('post', 'comment', NULL)),
    resource_id UUID,

    -- 触发用户
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_nickname VARCHAR(32),

    -- 通知内容
    content TEXT,

    -- 已读状态
    is_read BOOLEAN DEFAULT FALSE,

    -- 时间戳
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_notifications_user ON notifications(user_id);
CREATE INDEX idx_notifications_user_unread ON notifications(user_id, is_read) WHERE is_read = FALSE;
CREATE INDEX idx_notifications_created ON notifications(created_at DESC);
```

**通知类型**：

| type    | 说明   | 触发场景              |
| ------- | ---- | ----------------- |
| comment | 评论通知 | 有人评论了你的帖子/回复了你的评论 |
| like    | 点赞通知 | 有人点赞了你的帖子         |
| system  | 系统通知 | 系统推送的消息           |

***

### 3.2 reports（举报表）

```sql
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 外键：举报人
    reporter_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- 被举报资源
    resource_type VARCHAR(16) NOT NULL CHECK (resource_type IN ('post', 'comment')),
    resource_id UUID NOT NULL,

    -- 举报原因
    reason VARCHAR(16) NOT NULL CHECK (reason IN ('spam', 'harassment', 'misinformation', 'inappropriate', 'other')),
    description TEXT,

    -- 状态
    status SMALLINT DEFAULT 0 CHECK (status IN (0, 1, 2)),
    -- 状态：0-待处理，1-已处理，2-已驳回

    -- 处理信息
    handler_id UUID REFERENCES users(id) ON DELETE SET NULL,
    handle_result TEXT,
    handled_at TIMESTAMPTZ,

    -- 时间戳
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_reports_status ON reports(status) WHERE status = 0;
CREATE INDEX idx_reports_resource ON reports(resource_type, resource_id);
CREATE INDEX idx_reports_created ON reports(created_at DESC);
```

**举报原因**：

| reason         | 说明   |
| -------------- | ---- |
| spam           | 垃圾广告 |
| harassment     | 骚扰攻击 |
| misinformation | 虚假信息 |
| inappropriate  | 内容不当 |
| other          | 其他   |

***

## 四、P2 扩展阶段（可选表）

### 4.1 favorites（收藏表）

```sql
CREATE TABLE favorites (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- 外键：用户
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    -- 外键：帖子
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,

    -- 时间戳
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- 唯一约束：同一用户对同一帖子只能收藏一次
    CONSTRAINT unique_user_post_favorite UNIQUE (user_id, post_id)
);

CREATE INDEX idx_favorites_user ON favorites(user_id);
CREATE INDEX idx_favorites_post ON favorites(post_id);
```

**说明**：收藏与点赞结构完全一致，但语义不同（收藏=mark later，点赞=approval）。

***

## 五、ER实体关系图

```mermaid
erDiagram
    USERS ||--o{ POSTS : "发布"
    USERS ||--o{ LIKES : "点赞"
    USERS ||--o{ MESSAGES : "发送"
    USERS ||--o{ MESSAGES : "接收"
    USERS ||--o{ NOTIFICATIONS : "接收通知"
    USERS ||--o{ REPORTS : "举报"
    USERS ||--o{ FAVORITES : "收藏"

    POSTS ||--o{ LIKES : "被点赞"
    POSTS ||--o{ FAVORITES : "被收藏"
    POSTS ||--o{ REPORTS : "被举报"

    USERS {
        uuid id PK
        varchar openid UK
        varchar nickname
        varchar avatar
        smallint gender
        varchar bio
        varchar college
        varchar grade
        boolean is_blocked
        timestamptz created_at
    }

    POSTS {
        uuid id PK
        uuid author_id FK
        text content
        jsonb media_urls
        varchar type
        text[] tags
        boolean is_anonymous
        integer like_count
        jsonb comments
        smallint status
        timestamptz created_at
    }

    LIKES {
        uuid id PK
        uuid user_id FK
        uuid post_id FK
        timestamptz created_at
    }

    MESSAGES {
        uuid id PK
        uuid sender_id FK
        uuid receiver_id FK
        text content
        varchar msg_type
        boolean is_read
        timestamptz created_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        varchar type
        varchar resource_type
        uuid resource_id
        uuid actor_id FK
        varchar actor_nickname
        text content
        boolean is_read
        timestamptz created_at
    }

    REPORTS {
        uuid id PK
        uuid reporter_id FK
        varchar resource_type
        uuid resource_id
        varchar reason
        text description
        smallint status
        uuid handler_id FK
        text handle_result
        timestamptz handled_at
        timestamptz created_at
    }

    FAVORITES {
        uuid id PK
        uuid user_id FK
        uuid post_id FK
        timestamptz created_at
    }
```

***

## 六、数据表汇总

| 阶段     | 表名            | 主键   | 外键数 | 唯一约束 | 索引数 | 触发器 |
| ------ | ------------- | ---- | --- | ---- | --- | --- |
| **P0** | users         | UUID | 0   | 1    | 3   | 0   |
| **P0** | posts         | UUID | 1   | 0    | 6   | 1   |
| **P0** | likes         | UUID | 2   | 1    | 2   | 1   |
| **P0** | messages      | UUID | 2   | 0    | 5   | 0   |
| **P1** | notifications | UUID | 2   | 0    | 3   | 0   |
| **P1** | reports       | UUID | 2   | 0    | 3   | 0   |
| **P2** | favorites     | UUID | 2   | 1    | 2   | 0   |

**总计**：P0核心4张 + P1重要2张 + P2扩展1张 = **7张**

***

## 七、外键与级联删除汇总

| 表名            | 外键字段         | 引用表   | 级联删除     | 说明           |
| ------------- | ------------ | ----- | -------- | ------------ |
| posts         | author\_id   | users | CASCADE  | 用户删除，帖子删除    |
| likes         | user\_id     | users | CASCADE  | 用户删除，点赞删除    |
| likes         | post\_id     | posts | CASCADE  | 帖子删除，点赞删除    |
| messages      | sender\_id   | users | CASCADE  | 用户删除，发送的消息删除 |
| messages      | receiver\_id | users | CASCADE  | 用户删除，接收的消息删除 |
| notifications | user\_id     | users | CASCADE  | 用户删除，通知删除    |
| notifications | actor\_id    | users | SET NULL | 触发用户删除，通知保留空 |
| reports       | reporter\_id | users | CASCADE  | 用户删除，举报删除    |
| reports       | handler\_id  | users | SET NULL | 处理人删除，举报保留空  |
| favorites     | user\_id     | users | CASCADE  | 用户删除，收藏删除    |
| favorites     | post\_id     | posts | CASCADE  | 帖子删除，收藏删除    |

***

## 八、常见查询示例

### 8.1 获取帖子列表

```sql
-- 获取最新已发布帖子
SELECT p.*, u.nickname, u.avatar
FROM posts p
JOIN users u ON p.author_id = u.id
WHERE p.status = 1
ORDER BY p.created_at DESC
LIMIT 20 OFFSET 0;
```

### 8.2 点赞/取消点赞

```sql
-- 点赞
INSERT INTO likes (user_id, post_id) VALUES ('user_uuid', 'post_uuid');

-- 取消点赞
DELETE FROM likes WHERE user_id = 'user_uuid' AND post_id = 'post_uuid';

-- 检查是否已点赞
SELECT EXISTS(SELECT 1 FROM likes WHERE user_id = 'user_uuid' AND post_id = 'post_uuid');
```

### 8.3 添加评论

```sql
-- 添加评论（更新JSONB数组）
UPDATE posts
SET comments = comments || '{"id": "new_uuid", "user_id": "xxx", "nickname": "小明", "content": "写的真好", "parent_id": null, "created_at": "2026-05-31T10:00:00Z"}'::jsonb
WHERE id = 'post_uuid';
```

### 8.4 获取聊天记录

```sql
-- 获取两人聊天记录
SELECT * FROM messages
WHERE (sender_id = 'A' AND receiver_id = 'B')
   OR (sender_id = 'B' AND receiver_id = 'A')
ORDER BY created_at DESC
LIMIT 50;

-- 获取未读消息数
SELECT COUNT(*) FROM messages
WHERE receiver_id = 'xxx' AND is_read = FALSE;
```

***

## 九、版本更新说明

### V5.0 更新内容

按阶段划分核心/扩展功能：

| 阶段    | 表                             | 说明                |
| ----- | ----------------------------- | ----------------- |
| P0 核心 | users, posts, likes, messages | 4张表，包含注册/发布/点赞/私聊 |
| P1 重要 | notifications, reports        | 通知/举报，保障社区健康      |
| P2 扩展 | favorites                     | 收藏功能，可后续添加        |

设计原则：先跑通 P0（4张表），后续按需扩展。

### V4.0 更新内容

新增收藏、通知、举报功能，修复字段问题。

***

**文档版本**: V5.0
**创建日期**: 2026-05-31
