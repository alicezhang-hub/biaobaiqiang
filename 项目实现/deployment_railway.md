# Railway 部署指南

> 把后端部署到 Railway 公共云，**让任何人都能通过公网 URL 访问**。
> 配合 EdgeOne Pages 静态前端 = 全栈真公网。

---

## 一、为什么选 Railway？

| 选项 | 优点 | 缺点 |
|------|------|------|
| **Railway** ✅ | 5 分钟、一键从 GitHub 部署、免费 $5/月额度、自动 HTTPS | 额度用完会暂停 |
| Render | 类似 | 免费层 15 分钟无活动休眠 |
| Heroku | 老牌 | 2022 起取消免费层 |
| 自建云主机 | 完全可控 | 贵、要运维 |
| ngrok/cloudflared | 临时 | 电脑必须一直开机 |

**Railway 免费层**（$5 额度 ≈ 500 小时小项目运行），课设/演示完全够用。

---

## 二、准备：5 分钟

### 1. 注册 Railway 账号
- 打开 https://railway.app
- 点 **Login → Login with GitHub**
- 用你的 `alicezhang-hub` GitHub 登录
- （首次会要求绑定信用卡，**不扣费**，只验证身份）

### 2. 在 Railway 创建项目
- 进入 Dashboard：https://railway.app/dashboard
- 点 **New Project → Deploy from GitHub repo**
- 选 **`alicezhang-hub/biaobaiqiang`**
- 如果列表里没有，点 **Configure GitHub App** 添加权限

### 3. 配置服务
- 创建后会进到 Project 页面
- 看到唯一的卡片是空白的（Deploying...）
- 点卡片 → **Settings** 选项卡 → 设置：
  - **Root Directory**: `项目实现/backend`（**关键！**）
  - **Watch Paths**: `项目实现/backend/**`
  - **Start Command**: `python -X utf8 -u main.py`（如未自动从 Procfile 读取）
  - **Builder**: Nixpacks（自动）

### 4. 配置环境变量（关键！）

点 **Variables** 选项卡，**一个一个添加**：

| 变量名 | 值 | 说明 |
|--------|----|------|
| `LLM_API_KEY` | `sk-f572a62...`（你的真实 key） | 阿里云百炼 |
| `LLM_API_BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | 通义千问 |
| `LLM_MODEL` | `qwen-turbo` |  |
| `SUPABASE_URL` | `https://eujceteovdwwxfakvrpq.supabase.co` | |
| `SUPABASE_ANON_KEY` | `eyJhbG...` 你的 anon key | |
| `SUPABASE_SERVICE_ROLE_KEY` | `eyJhbG...` 你的 service_role key | |
| `LLM_TIMEOUT` | `30` | |
| `LLM_MAX_RETRIES` | `3` | |

> ⚠️ **千万不要把这些 key commit 到 GitHub**！Railway 是通过环境变量注入，不会污染代码库。

### 5. 等部署完成
- 进度条跑完 → 看到 "Deployed" 绿标
- 切到 **Deployments** 选项卡看日志，确认无 ERROR

### 6. 生成公网域名
- 卡片 **Settings** → **Networking** → 点 **Generate Domain**
- Railway 会分配一个 `xxx.up.railway.app` 域名
- **这就是你的后端公网 URL**

### 7. 验证后端
浏览器打开：
```
https://xxx.up.railway.app/health
```
应看到：
```json
{"status":"healthy","db":"supabase"}
```

如果 502/超时，看 Deployments 日志排查。

---

## 三、配置前端：让 EdgeOne 域名连到这个后端

### 方法 A：自动配置面板（推荐）

浏览器打开 EdgeOne 域名：
```
https://zhinengbiaobaiqiang-pkjrxk8v.edgeone.cool
```

**首次访问会自动弹出"配置后端地址"对话框**，粘贴：
```
https://xxx.up.railway.app
```
（不要带 /v1 后缀）

点保存 → 自动刷新 → 整个网站就连上后端了 ✅

### 方法 B：手动配置（调试用）
- F12 控制台执行：
  ```js
  localStorage.setItem('xxbq_railway_api', 'https://xxx.up.railway.app');
  location.reload();
  ```
- 或直接覆盖：
  ```js
  localStorage.setItem('xxbq_api_base', 'https://xxx.up.railway.app/v1');
  ```

---

## 四、让多用户测试

把 EdgeOne 域名发出去：
```
🎉 智能校园表白墙测试版
https://zhinengbiaobaiqiang-pkjrxk8v.edgeone.cool
```
- 支持**账号注册/登录**（首次会要求设密码）
- 支持**游客模式**（一键进入）
- 支持**手机号验证码**（演示码会显示在登录页）
- 每个用户数据隔离

---

## 五、常见问题

### Q1: Railway 部署失败，看 log 报 "ModuleNotFoundError: No module named 'xxx'"
**A**: 检查 `requirements.txt` 是否包含该模块。当前已经包含：
- fastapi, uvicorn, pydantic
- aiohttp, httpx
- supabase
- python-multipart
- PyJWT

如果还缺，看 `项目实现/backend` 里 `_*.py` 文件，扫一遍 `import` 加上即可。

### Q2: Railway 域名国内访问慢/超时
**A**: Railway 服务器在海外。如果用户在国内，**可改用腾讯云/阿里云 Serverless**：
- 阿里云函数计算：https://fc.console.aliyun.com
- 腾讯云 CloudBase：https://console.cloud.tencent.com/tcb
这两个有国内节点，免费额度也够用。

### Q3: 怎么更新代码？
**A**: 改完代码 → 推 GitHub → Railway 自动重新部署。无需手动操作。

### Q4: 域名想换成自己的？
**A**: Railway Settings → Networking → Custom Domain → 按提示配 DNS。

### Q5: 月费用？
**A**: 课设级别（10 人/天）每月 ≈ $0.5，远低于免费 $5 额度。**基本等于免费**。

---

## 六、最终架构图

```
┌────────────────────────────────────────────────────────┐
│ 用户浏览器 (任意网络)                                   │
│   ↓                                                    │
│ https://zhinengbiaobaiqiang-pkjrxk8v.edgeone.cool     │ ← EdgeOne Pages
│   ↓ fetch /v1/...                                      │   (静态前端)
│ https://xxx.up.railway.app/v1/...                      │ ← Railway
│   ↓ SQL/Auth                                           │   (FastAPI 后端)
│ Supabase (PostgreSQL)                                  │
│   ↓ LLM API                                            │
│ 阿里云通义千问 qwen-turbo                              │
└────────────────────────────────────────────────────────┘
```

3 个独立服务，每个都可以单独扩展/替换/升级。
