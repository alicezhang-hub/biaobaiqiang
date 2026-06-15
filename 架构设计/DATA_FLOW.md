# 数据流图

## 总览：数据完整流转

**数据从用户输入到最终存储的完整路径**

```
输入层 → 传输层 → 处理层 → 存储层 → 输出层
```

```mermaid
flowchart LR
    subgraph 输入层
        A[用户操作]
        B[图片/视频]
        C[文字内容]
    end

    subgraph 传输层
        D[COS上传]
        E[HTTPS请求]
    end

    subgraph 处理层
        F[内容审核]
        G[AI服务]
    end

    subgraph 存储层
        H[Supabase]
        I[Redis]
    end

    subgraph 输出层
        J[返回前端]
        K[推送通知]
    end

    A --> E
    B --> D
    C --> E
    D --> H
    E --> F
    F --> G
    G --> J
    H --> I
    I --> J
```

---

## 用户发布内容

**内容发布后经过审核后存储**

```
内容 → 媒体上传 → 内容审核 → Supabase存储 → 返回
```

```mermaid
flowchart TD
    A[用户输入内容] --> B[添加图片/视频]
    B --> C[选择话题标签]
    C --> D[设置匿名/实名]
    D --> E[点击发布]
    E --> F[前端验证]
    F --> G[上传媒体到COS]
    G --> H[内容安全审核]
    H --> I{审核通过?}
    I -->|是| J[保存到Supabase]
    I -->|否| K[返回审核失败]
    J --> L[返回发布成功]
    K --> M[提示用户修改]

    style I fill:#ff9800,color:#fff
    style J fill:#4caf50,color:#fff
    style K fill:#f44336,color:#fff
```

---

## 用户浏览内容

**浏览请求先查缓存，缓存未命中再查数据库**

```
刷新/加载 → 查询缓存 → 命中? → 是:直接返回 | 否:查库→写缓存→返回
```

```mermaid
flowchart TD
    A[下拉刷新/上拉加载] --> B[请求帖子列表]
    B --> C[查询Redis缓存]
    C --> D{缓存命中?}
    D -->|是| E[返回缓存数据]
    D -->|否| F[查询Supabase]
    F --> G[写入Redis缓存]
    G --> E
    E --> H[返回前端渲染]
    H --> I[用户浏览/点赞/评论]
```

---

## AI对话问答

**用户问题经意图识别后分流转：问答/推荐走SQL查询+LLM，闲聊直回复**

```
提问 → 意图识别 → 问答/推荐:关键词→SQL查询→LLM | 闲聊:直接回复 → 返回
```

```mermaid
flowchart TD
    A[用户输入问题] --> B[发送到API]
    B --> C[意图识别]
    C --> D{意图类型}

    D -->|推荐| E[提取关键词]
    D -->|问答| E
    D -->|闲聊| F[直接LLM回复]

    E --> G[PostgreSQL全文检索]
    G --> H[获取相关帖子]
    H --> I[拼接Prompt]
    I --> J[LLM生成回答]
    J --> K[返回回答+来源]

    F --> K

    style C fill:#ff9800,color:#fff
    style J fill:#ef5350,color:#fff
```

**意图识别规则**：

| 意图 | 匹配关键词 | 回答模式 |
|------|------------|----------|
| 推荐 | 推荐、想要、有什么好的 | 整合相关帖子推荐 |
| 问答 | 怎么、多少、几点、哪里 | 整合相关帖子回答 |
| 闲聊 | 你好、谢谢、再见 | 简单寒暄回复 |

**PostgreSQL全文检索示例**：

```sql
-- 用户问："食堂有什么好吃的"
-- 提取关键词：食堂、好吃
SELECT id, content, created_at FROM posts
WHERE to_tsvector('chinese', content) @@ to_tsquery('chinese', '食堂 & 好吃')
LIMIT 5
```

---

## 用户私聊

**消息根据接收者在线状态走实时推送或离线存储**

```
发送 → 身份验证 → 在线:推送 | 离线:存库+通知 → 已读→标记
```

```mermaid
flowchart TD
    A[用户A发送消息] --> B[消息发送到网关]
    B --> C[验证发送者身份]
    C --> D[检查接收者是否在线]
    D -->|在线| E[实时推送WebSocket]
    D -->|离线| F[存入Supabase]
    F --> G[发送离线通知]
    E --> H[用户B收到消息]
    G --> H
    H --> I[用户B确认已读]
    I --> J[标记消息已读]

    style E fill:#4caf50,color:#fff
```
