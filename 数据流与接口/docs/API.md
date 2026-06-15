# 智能校园表白墙 - 接口契约

| 文档版本 | 日期         | 更新说明                            |
| ---- | ---------- | ------------------------------- |
| V1.0 | 2026-05-31 | 初始版本                            |
| V1.1 | 2026-05-31 | 删除冗余字段，修复parent\_idx语义，发布帖子改为异步 |
| V1.2 | 2026-05-31 | 补充审核流程说明                        |
| V2.0 | 2026-05-31 | 新增收藏、通知、举报功能，修复数据库字段问题          |
| V3.0 | 2026-05-31 | 按阶段划分核心/扩展接口，P0仅核心接口            |

***

## 主要决策与改动

| # | 决策         | 理由                              |
| - | ---------- | ------------------------------- |
| 1 | 发布帖子接口改为异步 | 敏感词审核需后台处理，同步返回status由前端轮询，避免超时 |
| 2 | 删除冗余字段     | comment\_count由前端计算，避免数据不一致     |
| 3 | 分阶段接口设计    | P0仅16个核心接口，后续按需扩展，降低初期维护成本      |

***

## 一、阶段划分

| 阶段        | 说明            | 接口数量 | 包含功能        |
| --------- | ------------- | ---- | ----------- |
| **P0 核心** | 必须有才能跑起来的最小集合 | 12个  | 用户、帖子、点赞、私聊 |
| **P1 重要** | 社区健康必需        | 4个   | 通知、举报       |
| **P2 扩展** | 提升体验          | 3个   | 收藏          |

**设计原则**：先实现 P0，后续按需扩展。

***

## 二、通用约定

### 2.1 基础信息

| 项目    | 说明                                |
| ----- | --------------------------------- |
| 基础URL | `https://api.biaobaiqiang.com/v1` |
| 数据格式  | JSON                              |
| 编码    | UTF-8                             |
| 认证方式  | 微信授权（openid）                      |

### 2.2 通用响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

### 2.3 通用错误返回

| 错误码  | 说明      | 触发场景               |
| ---- | ------- | ------------------ |
| 0    | 成功      | -                  |
| 1001 | 参数错误    | 缺少必填参数、参数格式错误、参数超长 |
| 1002 | 未登录     | token缺失或无效         |
| 1003 | 无权限     | 操作他人资源、已被封禁        |
| 2001 | 资源不存在   | 帖子/用户不存在           |
| 2002 | 资源已存在   | 重复操作（如已点赞）         |
| 3001 | 服务器内部错误 | 数据库异常、系统故障         |

### 2.4 异步边界说明

| 标记 | 说明                          |
| -- | --------------------------- |
| 同步 | 请求-响应在同一逻辑链完成，实时返回结果        |
| 异步 | 请求后启动后台任务，立即返回任务ID，前端轮询获取结果 |

***

## 三、P0 核心接口

### 3.1 用户接口

#### 3.1.1 微信登录

| 项目         | 内容          |
| ---------- | ----------- |
| **HTTP方法** | POST        |
| **接口路径**   | /user/login |

**请求体**：

```json
{ "code": "xxxxxxxxxxxx" }
```

| 参数名  | 类型     | 必填 | 说明       |
| ---- | ------ | -- | -------- |
| code | string | 是  | 微信授权code |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "user": {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "nickname": "小明",
      "avatar": "https://example.com/avatar/xxx.jpg",
      "college": "计算机学院",
      "grade": "2023级"
    }
  }
}
```

**异步边界**：同步。

***

#### 3.1.2 获取用户信息

| 项目         | 内容           |
| ---------- | ------------ |
| **HTTP方法** | GET          |
| **接口路径**   | /user/info   |
| **认证**     | Bearer Token |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "nickname": "小明",
    "avatar": "https://example.com/avatar/xxx.jpg",
    "gender": 1,
    "bio": "每天都要加油呀",
    "college": "计算机学院",
    "grade": "2023级",
    "created_at": "2026-05-01T10:00:00Z"
  }
}
```

**异步边界**：同步。

***

#### 3.1.3 更新用户信息

| 项目         | 内容           |
| ---------- | ------------ |
| **HTTP方法** | PUT          |
| **接口路径**   | /user/info   |
| **认证**     | Bearer Token |

**请求体**：

```json
{
  "nickname": "小明同学",
  "avatar": "https://example.com/avatar/new.jpg",
  "bio": "新的个性签名",
  "college": "计算机学院",
  "grade": "2023级"
}
```

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "nickname": "小明同学",
    "avatar": "https://example.com/avatar/new.jpg",
    "bio": "新的个性签名",
    "college": "计算机学院",
    "grade": "2023级"
  }
}
```

**异步边界**：同步。

***

### 3.2 帖子接口

#### 3.2.1 发布帖子

| 项目         | 内容           |
| ---------- | ------------ |
| **HTTP方法** | POST         |
| **接口路径**   | /posts       |
| **认证**     | Bearer Token |

**请求体**：

```json
{
  "content": "今天在食堂发现一个超级好吃的窗口！推荐红烧肉拌饭~",
  "media_urls": [{"type": "image", "url": "https://example.com/img/1.jpg"}],
  "type": "share",
  "tags": ["食堂", "美食"],
  "is_anonymous": false
}
```

| 参数名           | 类型     | 必填 | 说明            |
| ------------- | ------ | -- | ------------- |
| content       | string | 是  | 正文内容，1-2000字符 |
| type          | string | 是  | 帖子类型          |
| media\_urls   | array  | 否  | 媒体URL数组       |
| tags          | array  | 否  | 标签数组          |
| is\_anonymous | bool   | 否  | 是否匿名，默认false  |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "post_id": "660e8400-e29b-41d4-a716-446655440001",
    "status": "pending",
    "created_at": "2026-05-31T10:00:00Z"
  }
}
```

| 字段          | 类型     | 说明                                    |
| ----------- | ------ | ------------------------------------- |
| post\_id    | string | 帖子ID                                  |
| status      | string | pending-审核中，approved-已发布，rejected-已拒绝 |
| created\_at | string | 创建时间                                  |

**审核流程**：

```
发布请求 → 敏感词检查 → { 未命中: approved 直接发布
                              命中: pending 等待审核 }
```

| status   | 含义   | 前端处理                  |
| -------- | ---- | --------------------- |
| approved | 已发布  | 显示帖子                  |
| pending  | 审核中  | 轮询 /posts/{id}/status |
| rejected | 审核拒绝 | 显示拒绝原因                |

**轮询逻辑**：pending 时每 3 秒查询一次，超时 60 秒提示用户稍后查看。

**异步边界**：异步。

***

#### 3.2.2 获取帖子状态

| 项目         | 内容                       |
| ---------- | ------------------------ |
| **HTTP方法** | GET                      |
| **接口路径**   | /posts/{post\_id}/status |
| **认证**     | Bearer Token             |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "post_id": "660e8400-e29b-41d4-a716-446655440001",
    "status": "approved",
    "reject_reason": null
  }
}
```

**异步边界**：同步。

***

#### 3.2.3 获取帖子列表

| 项目         | 内容           |
| ---------- | ------------ |
| **HTTP方法** | GET          |
| **接口路径**   | /posts       |
| **认证**     | Bearer Token |

**查询参数**：

| 参数名        | 类型     | 必填 | 说明             |
| ---------- | ------ | -- | -------------- |
| page       | int    | 否  | 页码，默认1         |
| page\_size | int    | 否  | 每页数量，默认20，最大50 |
| type       | string | 否  | 筛选类型           |
| keyword    | string | 否  | 搜索关键词          |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "id": "660e8400-e29b-41d4-a716-446655440001",
        "author": {
          "id": "550e8400-e29b-41d4-a716-446655440000",
          "nickname": "小明",
          "avatar": "https://example.com/avatar/xxx.jpg"
        },
        "content": "今天在食堂发现一个超级好吃的窗口！",
        "media_urls": [{"type": "image", "url": "https://example.com/img/1.jpg"}],
        "type": "share",
        "tags": ["食堂", "美食"],
        "like_count": 12,
        "created_at": "2026-05-31T10:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 100,
      "total_pages": 5
    }
  }
}
```

**注意**：`like_count` 从 posts 表直接读取，评论数由前端用 `jsonb_array_length(comments)` 计算。

**异步边界**：同步。

***

#### 3.2.4 获取单个帖子

| 项目         | 内容                |
| ---------- | ----------------- |
| **HTTP方法** | GET               |
| **接口路径**   | /posts/{post\_id} |
| **认证**     | Bearer Token      |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "660e8400-e29b-41d4-a716-446655440001",
    "author": {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "nickname": "小明",
      "avatar": "https://example.com/avatar/xxx.jpg"
    },
    "content": "今天在食堂发现一个超级好吃的窗口！推荐红烧肉拌饭~",
    "media_urls": [{"type": "image", "url": "https://example.com/img/1.jpg"}],
    "type": "share",
    "tags": ["食堂", "美食"],
    "like_count": 12,
    "comments": [
      {
        "id": "comment-001",
        "user_id": "user-002",
        "nickname": "小红",
        "content": "真的吗？哪个窗口？",
        "parent_id": null,
        "created_at": "2026-05-31T10:30:00Z"
      },
      {
        "id": "comment-002",
        "user_id": "user-003",
        "nickname": "小李",
        "content": "三楼窗口",
        "parent_id": "comment-001",
        "created_at": "2026-05-31T10:35:00Z"
      }
    ],
    "is_liked": true,
    "created_at": "2026-05-31T10:00:00Z"
  }
}
```

**comments字段结构**：

| 字段          | 类型     | 说明               |
| ----------- | ------ | ---------------- |
| id          | string | 评论ID（UUID）       |
| user\_id    | string | 评论者用户ID          |
| nickname    | string | 评论者昵称            |
| content     | string | 评论内容             |
| parent\_id  | string | 父评论ID，null表示一级评论 |
| created\_at | string | 评论时间             |

**异步边界**：同步。

***

#### 3.2.5 删除帖子

| 项目         | 内容                |
| ---------- | ----------------- |
| **HTTP方法** | DELETE            |
| **接口路径**   | /posts/{post\_id} |
| **认证**     | Bearer Token      |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": null
}
```

**异步边界**：同步。

***

### 3.3 互动接口

#### 3.3.1 点赞帖子

| 项目         | 内容                     |
| ---------- | ---------------------- |
| **HTTP方法** | POST                   |
| **接口路径**   | /posts/{post\_id}/like |
| **认证**     | Bearer Token           |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "is_liked": true,
    "like_count": 13
  }
}
```

**异步边界**：同步。

***

#### 3.3.2 取消点赞

| 项目         | 内容                     |
| ---------- | ---------------------- |
| **HTTP方法** | DELETE                 |
| **接口路径**   | /posts/{post\_id}/like |
| **认证**     | Bearer Token           |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "is_liked": false,
    "like_count": 12
  }
}
```

**异步边界**：同步。

***

#### 3.3.3 添加评论

| 项目         | 内容                         |
| ---------- | -------------------------- |
| **HTTP方法** | POST                       |
| **接口路径**   | /posts/{post\_id}/comments |
| **认证**     | Bearer Token               |

**请求体**：

```json
{
  "content": "真的吗？哪个窗口？",
  "parent_id": null
}
```

| 参数名        | 类型     | 必填 | 说明               |
| ---------- | ------ | -- | ---------------- |
| content    | string | 是  | 评论内容，1-500字符     |
| parent\_id | string | 否  | 父评论ID，null表示一级评论 |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "770e8400-e29b-41d4-a716-446655440003",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "nickname": "小明",
    "content": "真的吗？哪个窗口？",
    "parent_id": null,
    "created_at": "2026-05-31T11:00:00Z"
  }
}
```

**异步边界**：同步。

***

#### 3.3.4 获取我点赞的帖子

| 项目         | 内容           |
| ---------- | ------------ |
| **HTTP方法** | GET          |
| **接口路径**   | /user/likes  |
| **认证**     | Bearer Token |

**查询参数**：

| 参数名        | 类型  | 必填 | 说明        |
| ---------- | --- | -- | --------- |
| page       | int | 否  | 页码，默认1    |
| page\_size | int | 否  | 每页数量，默认20 |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "post_id": "660e8400-e29b-41d4-a716-446655440001",
        "liked_at": "2026-05-31T10:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 5
    }
  }
}
```

**异步边界**：同步。

***

### 3.4 私聊接口

#### 3.4.1 发送消息

| 项目         | 内容           |
| ---------- | ------------ |
| **HTTP方法** | POST         |
| **接口路径**   | /messages    |
| **认证**     | Bearer Token |

**请求体**：

```json
{
  "receiver_id": "770e8400-e29b-41d4-a716-446655440002",
  "content": "你好呀！看到你的帖子想认识一下~",
  "msg_type": "text"
}
```

| 参数名          | 类型     | 必填 | 说明                     |
| ------------ | ------ | -- | ---------------------- |
| receiver\_id | string | 是  | 接收者用户ID                |
| content      | string | 是  | 消息内容，1-1000字符          |
| msg\_type    | string | 否  | 消息类型：text/image，默认text |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "880e8400-e29b-41d4-a716-446655440003",
    "sender_id": "550e8400-e29b-41d4-a716-446655440000",
    "receiver_id": "770e8400-e29b-41d4-a716-446655440002",
    "content": "你好呀！看到你的帖子想认识一下~",
    "msg_type": "text",
    "is_read": false,
    "created_at": "2026-05-31T12:00:00Z"
  }
}
```

**异步边界**：同步。

***

#### 3.4.2 获取聊天记录

| 项目         | 内容                   |
| ---------- | -------------------- |
| **HTTP方法** | GET                  |
| **接口路径**   | /messages/{user\_id} |
| **认证**     | Bearer Token         |

**查询参数**：

| 参数名        | 类型  | 必填 | 说明        |
| ---------- | --- | -- | --------- |
| page       | int | 否  | 页码，默认1    |
| page\_size | int | 否  | 每页数量，默认50 |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "id": "880e8400-e29b-41d4-a716-446655440003",
        "sender_id": "550e8400-e29b-41d4-a716-446655440000",
        "receiver_id": "770e8400-e29b-41d4-a716-446655440002",
        "content": "你好呀！",
        "msg_type": "text",
        "is_read": true,
        "created_at": "2026-05-31T12:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 50,
      "total": 2
    }
  }
}
```

**异步边界**：同步。

***

#### 3.4.3 获取会话列表

| 项目         | 内容                      |
| ---------- | ----------------------- |
| **HTTP方法** | GET                     |
| **接口路径**   | /messages/conversations |
| **认证**     | Bearer Token            |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "user": {
          "id": "770e8400-e29b-41d4-a716-446655440002",
          "nickname": "小红",
          "avatar": "https://example.com/avatar/red.jpg"
        },
        "last_message": "嗨，你好！",
        "last_message_at": "2026-05-31T12:05:00Z",
        "unread_count": 1
      }
    ]
  }
}
```

**异步边界**：同步。

***

#### 3.4.4 标记消息已读

| 项目         | 内容                        |
| ---------- | ------------------------- |
| **HTTP方法** | PUT                       |
| **接口路径**   | /messages/read/{user\_id} |
| **认证**     | Bearer Token              |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "read_count": 1
  }
}
```

**异步边界**：同步。

***

## 四、P1 重要接口

### 4.1 通知接口

#### 4.1.1 获取通知列表

| 项目         | 内容             |
| ---------- | -------------- |
| **HTTP方法** | GET            |
| **接口路径**   | /notifications |
| **认证**     | Bearer Token   |

**查询参数**：

| 参数名        | 类型     | 必填 | 说明                       |
| ---------- | ------ | -- | ------------------------ |
| page       | int    | 否  | 页码，默认1                   |
| page\_size | int    | 否  | 每页数量，默认20                |
| type       | string | 否  | 筛选类型：comment/like/system |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "id": "110e8400-e29b-41d4-a716-446655440005",
        "type": "comment",
        "resource_type": "post",
        "resource_id": "660e8400-e29b-41d4-a716-446655440001",
        "actor": {
          "id": "550e8400-e29b-41d4-a716-446655440000",
          "nickname": "小明",
          "avatar": "https://example.com/avatar/xxx.jpg"
        },
        "content": "小明 评论了你的帖子：写的真好",
        "is_read": false,
        "created_at": "2026-05-31T10:30:00Z"
      }
    ],
    "unread_count": 3,
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 10
    }
  }
}
```

**通知类型说明**：

| type    | 说明   | 内容格式              |
| ------- | ---- | ----------------- |
| comment | 评论通知 | "xxx 评论了你的帖子：..." |
| like    | 点赞通知 | "xxx 点赞了你的帖子"     |
| system  | 系统通知 | 系统推送内容            |

**异步边界**：同步。

***

#### 4.1.2 标记单条通知已读

| 项目         | 内容                                     |
| ---------- | -------------------------------------- |
| **HTTP方法** | PUT                                    |
| **接口路径**   | /notifications/read/{notification\_id} |
| **认证**     | Bearer Token                           |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": null
}
```

**异步边界**：同步。

***

#### 4.1.3 标记全部通知已读

| 项目         | 内容                      |
| ---------- | ----------------------- |
| **HTTP方法** | PUT                     |
| **接口路径**   | /notifications/read/all |
| **认证**     | Bearer Token            |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "read_count": 5
  }
}
```

**异步边界**：同步。

***

### 4.2 举报接口

#### 4.2.1 举报帖子/评论

| 项目         | 内容                       |
| ---------- | ------------------------ |
| **HTTP方法** | POST                     |
| **接口路径**   | /posts/{post\_id}/report |
| **认证**     | Bearer Token             |

**请求体**：

```json
{
  "resource_type": "post",
  "reason": "spam",
  "description": "这条帖子是广告内容"
}
```

| 参数名            | 类型     | 必填 | 说明                                                      |
| -------------- | ------ | -- | ------------------------------------------------------- |
| resource\_type | string | 是  | 资源类型：post/comment                                       |
| comment\_id    | string | 否  | 当 resource\_type=comment 时必填                            |
| reason         | string | 是  | 举报原因：spam/harassment/misinformation/inappropriate/other |
| description    | string | 否  | 补充说明                                                    |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "report_id": "990e8400-e29b-41d4-a716-446655440004",
    "created_at": "2026-05-31T12:00:00Z"
  }
}
```

**异步边界**：同步。

***

## 五、P2 扩展接口

### 5.1 收藏接口

#### 5.1.1 收藏帖子

| 项目         | 内容                         |
| ---------- | -------------------------- |
| **HTTP方法** | POST                       |
| **接口路径**   | /posts/{post\_id}/favorite |
| **认证**     | Bearer Token               |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "is_favorited": true,
    "created_at": "2026-05-31T10:00:00Z"
  }
}
```

**异步边界**：同步。

***

#### 5.1.2 取消收藏

| 项目         | 内容                         |
| ---------- | -------------------------- |
| **HTTP方法** | DELETE                     |
| **接口路径**   | /posts/{post\_id}/favorite |
| **认证**     | Bearer Token               |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "is_favorited": false
  }
}
```

**异步边界**：同步。

***

#### 5.1.3 获取我的收藏

| 项目         | 内容              |
| ---------- | --------------- |
| **HTTP方法** | GET             |
| **接口路径**   | /user/favorites |
| **认证**     | Bearer Token    |

**查询参数**：

| 参数名        | 类型  | 必填 | 说明        |
| ---------- | --- | -- | --------- |
| page       | int | 否  | 页码，默认1    |
| page\_size | int | 否  | 每页数量，默认20 |

**响应体（成功）**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "post": {
          "id": "660e8400-e29b-41d4-a716-446655440001",
          "author": {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "nickname": "小明",
            "avatar": "https://example.com/avatar/xxx.jpg"
          },
          "content": "今天在食堂发现一个超级好吃的窗口！",
          "type": "share",
          "like_count": 12
        },
        "favorited_at": "2026-05-31T10:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 5
    }
  }
}
```

**异步边界**：同步。

***

## 六、接口汇总表

### P0 核心接口（12个）

| 接口                        | HTTP方法 | 认证 | 同步/异步  |
| ------------------------- | ------ | -- | ------ |
| /user/login               | POST   | 否  | 同步     |
| /user/info                | GET    | 是  | 同步     |
| /user/info                | PUT    | 是  | 同步     |
| /posts                    | GET    | 是  | 同步     |
| /posts                    | POST   | 是  | **异步** |
| /posts/{id}               | GET    | 是  | 同步     |
| /posts/{id}               | DELETE | 是  | 同步     |
| /posts/{id}/status        | GET    | 是  | 同步     |
| /posts/{id}/like          | POST   | 是  | 同步     |
| /posts/{id}/like          | DELETE | 是  | 同步     |
| /posts/{id}/comments      | POST   | 是  | 同步     |
| /user/likes               | GET    | 是  | 同步     |
| /messages                 | POST   | 是  | 同步     |
| /messages/{user\_id}      | GET    | 是  | 同步     |
| /messages/conversations   | GET    | 是  | 同步     |
| /messages/read/{user\_id} | PUT    | 是  | 同步     |

### P1 重要接口（4个）

| 接口                       | HTTP方法 | 认证 | 同步/异步 |
| ------------------------ | ------ | -- | ----- |
| /notifications           | GET    | 是  | 同步    |
| /notifications/read/{id} | PUT    | 是  | 同步    |
| /notifications/read/all  | PUT    | 是  | 同步    |
| /posts/{id}/report       | POST   | 是  | 同步    |

### P2 扩展接口（3个）

| 接口                   | HTTP方法 | 认证 | 同步/异步 |
| -------------------- | ------ | -- | ----- |
| /posts/{id}/favorite | POST   | 是  | 同步    |
| /posts/{id}/favorite | DELETE | 是  | 同步    |
| /user/favorites      | GET    | 是  | 同步    |

***

## 七、版本更新说明

### V3.0 更新内容

按阶段划分核心/扩展接口：

| 阶段    | 接口数 | 包含功能        |
| ----- | --- | ----------- |
| P0 核心 | 16个 | 用户、帖子、点赞、私聊 |
| P1 重要 | 4个  | 通知、举报       |
| P2 扩展 | 3个  | 收藏          |

设计原则：先实现 P0，后续按需扩展。

### V2.0 更新内容

新增收藏、通知、举报功能，修复数据库字段问题。

***

**文档版本**: V3.0
**创建日期**: 2026-05-31
