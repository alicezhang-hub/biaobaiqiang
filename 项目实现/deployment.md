# 校园表白墙 部署文档

本文档介绍如何把校园表白墙项目部署到可对外访问的环境。

> 当前仓库的后端默认监听 `http://0.0.0.0:8001`，前端静态文件（index.html / login.html / ai-chat.html / profile.html / auth.js）由后端的 `main.py` 直接托管。

---

## 一、目录结构（部署时需要保留）

```
项目根/
├── 项目实现/
│   ├── backend/                # 后端（FastAPI）
│   │   ├── main.py             # 入口，启动 uvicorn
│   │   ├── auth_api.py
│   │   ├── api.py
│   │   ├── database.py
│   │   ├── agents/             # AI Agents
│   │   ├── .env                # Supabase URL/Key（敏感）
│   │   ├── requirements.txt
│   │   └── venv/               # 虚拟环境
│   └── frontend/               # 前端
│       ├── index.html
│       ├── login.html
│       ├── ai-chat.html
│       ├── profile.html
│       ├── simple-post.html
│       └── auth.js
```

后端会从 `项目实现/backend/.env` 读取 Supabase 凭据。  
前端调用的 API 地址由前端 `auth.js` / 各 html 顶部 `API_BASE` 决定：

```js
const API_BASE = (location.hostname === '127.0.0.1' || location.hostname === 'localhost')
    ? 'http://127.0.0.1:8001'
    : `${location.protocol}//${location.hostname}:8001`;
```

也就是说：**前端和后端必须部署在同一个域名（或同一个内网 IP）下，且后端端口是 8001**，否则需要相应改前端 `API_BASE`。

---

## 二、本地/局域网部署（最简单）

适用：内网多人共同使用 / 课程演示。

### 1. 启动后端

```powershell
cd 项目实现\backend
.\venv\Scripts\python.exe -X utf8 -u main.py
```

启动后会看到：
```
Uvicorn running on http://0.0.0.0:8001 (Press CTRL+C to quit)
```

### 2. 让同局域网同学访问

- 查看本机内网 IP：`ipconfig`（一般是 `192.168.x.x`）
- 防火墙放行 8001 端口（首次启动 Windows 会弹窗询问）
- 同网同学在浏览器打开：`http://192.168.x.x:8001/`
- 前端会自动用 `http://192.168.x.x:8001` 作为 API 地址

---

## 三、ngrok 公网临时方案（演示推荐）

> 适用：临时给老师/同学远程演示，不想备案 / 不想买服务器。

### 1. 下载 ngrok

官网：https://ngrok.com/download ，注册后拿到 authtoken。

### 2. 启动后端（同上）

```powershell
cd 项目实现\backend
.\venv\Scripts\python.exe -X utf8 -u main.py
```

### 3. 用 ngrok 暴露 8001 端口

新开一个终端：

```powershell
ngrok config add-authtoken <你的authtoken>
ngrok http 8001
```

ngrok 会显示一行形如下面的地址：

```
Forwarding   https://xxxx-xxxx-xxxx-xxxx.ngrok-free.app -> http://localhost:8001
```

把 `https://xxxx-xxxx-xxxx-xxxx.ngrok-free.app` 发给同学即可访问。

注意：
- 免费版 ngrok 链接 2 小时过期，每次启动会变
- 访问时浏览器会显示"ngrok 警告页"，需要点"Visit Site"
- 后端 `.env` 里的 `SUPABASE_URL` 是公网可达的（Supabase 自带公网），所以不需要再改

### 4. 同 ngrok 暴露的 HTTPS 下，前端会自动用 `https://xxx.ngrok-free.app:8001` 调用 API

但 ngrok 默认会做 80/443 转发，前端访问 `https://xxx.ngrok-free.app` 即可（同源）。
**如果想前后端都走 ngrok，需要两个 ngrok 进程：**
- 一个映射前端（`ngrok http 8001`）
- 前端的 `API_BASE` 需要改成另一个 ngrok 地址并加 CORS

简单做法：**只暴露后端 8001**，前端继续走 `http://127.0.0.1:8001` 在本机打开。  
如果要彻底外网访问前端，再做下面"四"的方案。

---

## 四、云主机部署（生产推荐）

> 适用：长期对外提供服务的演示/毕设。

### 方案 A：单机一台云主机（最省）

1. **准备一台云主机**（阿里云 ECS / 腾讯云 CVM / 华为云 ECS），系统选 **Windows Server 2019/2022** 或 **Ubuntu 22.04**。
2. **安装 Python 3.10+**，克隆仓库。
3. **创建虚拟环境并安装依赖**：

   ```bash
   cd 项目实现/backend
   python -m venv venv
   # Windows:
   venv\Scripts\python.exe -m pip install -r requirements.txt
   # Linux:
   source venv/bin/activate && pip install -r requirements.txt
   ```

4. **配置 `.env`**（项目实现/backend/.env）：

   ```
   SUPABASE_URL=https://xxxxx.supabase.co
   SUPABASE_ANON_KEY=eyJ...
   SUPABASE_SERVICE_ROLE_KEY=eyJ...
   ```

5. **用 nohup / systemd 守护后端**：

   ```bash
   # Linux: 在 /etc/systemd/system/xxbq.service
   [Unit]
   Description=xxbq backend
   After=network.target

   [Service]
   WorkingDirectory=/home/ubuntu/项目实现/backend
   ExecStart=/home/ubuntu/项目实现/backend/venv/bin/python -X utf8 -u main.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable xxbq
   sudo systemctl start xxbq
   sudo systemctl status xxbq
   ```

6. **Nginx 反向代理（强烈推荐）**：

   ```nginx
   server {
       listen 80;
       server_name your.domain.com;

       location / {
           proxy_pass http://127.0.0.1:8001;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

7. **加 HTTPS**（推荐用 Let's Encrypt + certbot）：

   ```bash
   sudo certbot --nginx -d your.domain.com
   ```

8. **域名解析**：到域名服务商把 `your.domain.com` 解析到云主机公网 IP。

9. **云主机安全组**：放行 80/443（以及 8001 如果想保留直连访问）。

访问 `https://your.domain.com/` 即可。

### 方案 B：前后端分离（云函数 + 静态托管）

如果想用 Vercel/Netlify 托管前端，Supabase 做后端，可以：

- 前端部署到 Vercel
- 后端用 Railway / Render / Fly.io 部署
- 把前端 `auth.js` 里的 `API_BASE` 改成 `https://api.your.domain.com`

不在本仓库默认范围内，按需扩展。

---

## 五、生产环境的安全建议

1. **`SUPABASE_SERVICE_ROLE_KEY` 是管理员密钥**（可绕过 RLS），**绝对不能暴露给前端**。本仓库后端在云端运行、不托管给前端，安全性 OK。
2. **改密码哈希参数**：`auth_api.py` 里用了 PBKDF2-HMAC-SHA256 / 120000 轮，生产环境可调到 200000+。
3. **限流**：可在 Nginx 加 `limit_req_zone`。
4. **HTTPS**：公网必须 HTTPS，否则 `Authorization` 头会明文传输。
5. **会话管理**：本项目 `session_token` 存在 users 表里，过期由后端判断。**用户退出登录时一定要调 `/v1/auth/logout`**，否则 token 在过期前都有效。

---

## 六、常见问题

| 现象 | 排查 |
|---|---|
| 启动后 `curl /health` 报 500 | 检查 `.env` 是否在 backend 目录下、key 长度是否对 |
| 别人访问主页 404 | 防火墙没放行 8001 端口，或后端只绑了 127.0.0.1 |
| ngrok 链接能进主页但调 API 报 CORS | 浏览器把前端和 API 当两个 origin，要么改用同源（让后端同时托管前端），要么后端加 CORS 中间件 |
| 登录后提示"账号不存在或密码不对" | 检查 `_rows(db.table(...))` 后面是否带了 `.execute()`（这是项目最常见的 bug） |
| localStorage 里 token 还在但接口报"未登录" | 服务端 `users.session_token` 与前端不一致，调用 `/v1/auth/renew` 重新生成 |

---

如有问题可提 Issue 或联系项目作者。
