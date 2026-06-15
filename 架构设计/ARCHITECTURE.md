# 智能校园表白墙 - 系统架构图

---

## 一、系统分层架构（更新版）

```mermaid
graph TB
    subgraph L1["L1 前端层"]
        MiniApp["微信小程序"]
    end

    subgraph L2["L2 网关层"]
        Gateway["API Gateway"]
        Auth["Token验证"]
        Validate["参数校验"]
    end

    subgraph L3["L3 业务层 & 工作流层"]
        Workflow["Workflow Engine"]
        Handler["业务Handler"]
        Post["帖子服务"]
        User["用户服务"]
        Chat["私聊服务"]
    end

    subgraph L4["L4 AI层"]
        Intent["LLM 理解意图"]
        CodeGen["LLM 生成代码"]
        Optimize["LLM 优化代码"]
    end

    subgraph L5["L5 工具层"]
        ToolRouter["Tool Router"]
        DB["数据库工具"]
        File["文件工具"]
        Audit["审核工具"]
    end

    subgraph L6["L6 数据层"]
        Supabase["Supabase"]
        Redis["Redis"]
        COS["COS存储"]
        Tasks["Tasks表<br/>(异步任务)"]
    end

    %% 用户请求流程
    MiniApp --> Gateway
    Gateway --> Auth
    Auth --> Validate
    Validate --> Workflow

    %% 工作流核心
    Workflow --> Handler
    Handler --> Post
    Handler --> User
    Handler --> Chat

    %% AI层串链
    Handler --> Intent
    Intent --> CodeGen
    CodeGen --> Optimize
    Optimize --> ToolRouter

    %% 工具层分发
    ToolRouter --> DB
    ToolRouter --> File
    ToolRouter --> Audit

    %% 数据层
    DB --> Supabase
    File --> COS
    Workflow --> Tasks
    Tasks --> Supabase

    %% 返回路径
    DB --> Workflow
    File --> Workflow
    Audit --> Workflow
    Workflow --> Gateway

    style L1 fill:#e3f2fd
    style L2 fill:#e8f5e9
    style L3 fill:#fff3e0
    style L4 fill:#ffccbc
    style L5 fill:#f3e5f5
    style L6 fill:#e0f7fa
```

**分层说明**：

| 层级 | 职责 | 组件 |
|------|------|------|
| L1 前端层 | 用户交互界面 | 微信小程序 |
| L2 网关层 | 统一鉴权、请求路由 | API Gateway、Token验证、参数校验 |
| L3 业务层 | 核心业务逻辑 | Workflow Engine、业务Handler |
| L4 AI层 | AI处理串链 | LLM理解→生成→优化 |
| L5 工具层 | 工具调用分发 | Tool Router、数据库/文件/审核工具 |
| L6 数据层 | 数据存储 | Supabase、Redis、COS、Tasks表 |

---

## 二、工作流位置标注

```mermaid
flowchart TB
    subgraph 工作流内部["工作流引擎内部"]
        direction TB
        W1[接收请求] --> W2{是否异步?}
        W2 -->|同步| W3[立即执行]
        W2 -->|异步| W4[创建Tasks记录]
        W4 --> W5[放入队列]
        W3 --> W6[Tool Router]
        W5 --> W6
        W6 --> W7[AI处理]
        W7 --> W8[工具执行]
        W8 --> W9[结果写回]
        W9 --> W10[更新Tasks状态]
        W10 --> W11[返回响应]
    end

    L2 --> 工作流内部
    工作流内部 --> Gateway

    style 工作流内部 fill:#fff9c4,stroke:#f57f17,stroke-width:2px
```

---

## 三、关键数据流

### 3.1 同步数据流（实时响应）

```mermaid
sequenceDiagram
    participant User as 用户
    participant GW as 网关层
    participant WF as 工作流引擎
    participant AI as AI层
    participant Tool as 工具层
    participant DB as Supabase

    User->>GW: HTTP请求
    GW->>WF: 验证通过
    WF->>AI: 发送用户Query
    AI->>AI: 理解意图
    AI->>AI: 生成代码
    AI->>AI: 优化代码
    AI->>Tool: ToolCall请求
    Tool->>DB: SQL操作
    DB-->>Tool: 查询结果
    Tool-->>AI: 工具返回
    AI-->>WF: 最终结果
    WF-->>GW: 响应数据
    GW-->>User: HTTP响应
```

### 3.2 异步数据流（发布帖子审核）

```mermaid
sequenceDiagram
    participant User as 用户
    participant GW as 网关层
    participant WF as 工作流引擎
    participant Task as Tasks表
    participant Queue as 任务队列
    participant Audit as 审核工具
    participant DB as Supabase

    User->>GW: POST /posts
    GW->>WF: 创建帖子请求
    WF->>Task: INSERT pending
    WF-->>GW: {post_id, status: pending}
    GW-->>User: 立即返回
    Task-->>Queue: 推入审核队列
    Queue->>Audit: 获取审核任务
    Audit->>DB: 敏感词检测
    DB-->>Audit: 检测结果
    alt 通过
        Audit->>Task: UPDATE status=approved
        Audit->>DB: UPDATE posts.status=1
    else 拒绝
        Audit->>Task: UPDATE status=rejected
        Audit->>DB: UPDATE posts.status=2
    end
```

---

## 四、任务状态表结构

```mermaid
erDiagram
    TASKS {
        uuid id PK
        varchar type
        varchar resource_type
        uuid resource_id
        smallint status
        jsonb result
        text error_message
        timestamptz created_at
        timestamptz started_at
        timestamptz completed_at
    }

    POSTS ||--o{ TASKS : "触发"
    TASKS {
        string post_audit "帖子审核"
        string notification "通知推送"
        string ai_generate "AI生成"
    }
```

### 状态流转

| 状态 | 值 | 说明 |
|------|-----|------|
| pending | 0 | 待执行 |
| processing | 1 | 执行中 |
| completed | 2 | 已完成 |
| failed | 3 | 失败（可重试） |

---

## 五、与原架构对比

| 变化项 | 原架构 | 新架构 |
|--------|--------|--------|
| AI处理 | 单一LLM调用 | H→I→J串链 |
| 异步任务 | 无专门设计 | Tasks表统一管理 |
| 工具层 | 散落各处 | Tool Router统一分发 |
| 数据流 | 不清晰 | 同步/异步分离 |

---

**版本**：V4.0（工作流版）
