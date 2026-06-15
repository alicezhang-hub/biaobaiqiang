# 校园表白墙（零代码课程项目）

> 一个基于 **FastAPI + Supabase + 5 Agent 协同 AI** 的校园表白墙 Web 应用，支持登录注册、AI 智能推荐、语义搜索、自定义表情包等功能。

## 一、目录结构

```
项目根/
├── 项目实现/
│   ├── backend/                # 后端（FastAPI）
│   │   ├── main.py             # 入口
│   │   ├── auth_api.py         # 登录注册（11 个接口）
│   │   ├── api.py              # 帖子/评论/点赞接口
│   │   ├── database.py         # Supabase 客户端
│   │   ├── agents/             # 5 个 AI Agent
│   │   ├── sql/                # 数据库迁移脚本
│   │   ├── .env.example        # 脱敏配置
│   │   └── requirements.txt
│   ├── frontend/               # 前端
│   │   ├── index.html          # 主页（帖子流）
│   │   ├── login.html          # 登录/注册（4 Tab）
│   │   ├── ai-chat.html        # AI 聊天推荐
│   │   ├── profile.html        # 个人中心
│   │   ├── simple-post.html    # 发帖
│   │   └── auth.js             # 登录态管理
│   └── deployment.md           # 部署文档
└── supabase_schema.sql         # Supabase 建表脚本
```

## 二、本地启动

```powershell
# 1. 安装依赖
cd 项目实现\backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 复制 .env.example → .env 并填入真实 key
copy .env.example .env

# 3. 在 Supabase 后台执行 sql/migration_login.sql 迁移 users 表

# 4. 启动后端
.\venv\Scripts\python.exe -X utf8 -u main.py
```

打开 `http://127.0.0.1:8001/` 即可访问。

## 三、EdgeOne Pages 部署

> EdgeOne Pages 适合部署**纯静态前端**。后端请部署到云函数/Railway/Render/Fly.io。

### 前端部署（EdgeOne Pages）

1. 把仓库关联到 EdgeOne Pages
2. 构建配置：
   - **构建命令**：留空（纯静态）
   - **输出目录**：`项目实现/frontend`
3. 部署后访问 EdgeOne 提供的 `*.edgeone.app` 域名

### 后端部署（必须独立）

EdgeOne Pages 不支持长连接 Python 进程，建议把后端单独部署：

| 平台 | 适合 | 费用 |
|---|---|---|
| Railway | 一键部署 Python | 免费额度/月 5$ |
| Render | 免费层 | 免费但会休眠 |
| Fly.io | 全球节点 | 免费额度 |
| 阿里云函数计算 | 国内访问快 | 按调用付费 |

部署步骤：
1. 把仓库克隆到上述平台
2. 设置环境变量 `SUPABASE_URL / SUPABASE_ANON_KEY / SUPABASE_SERVICE_ROLE_KEY / LLM_API_KEY`
3. 启动命令 `python main.py` 或 `uvicorn main:app --host 0.0.0.0 --port 8000`
4. 拿到后端公网地址，例如 `https://xxbq-api.railway.app`

### 联调：把前端连到后端

修改 `项目实现/frontend/auth.js` 顶部的 `API_BASE`：

```js
// 改成你后端的公网地址
const API_BASE = 'https://xxbq-api.railway.app';
```

## 四、详细文档

见 [项目实现/deployment.md](项目实现/deployment.md)。

## 五、默认演示账号

- 手机号：`13800138000`
- 验证码：`123456`（开发模式固定）
