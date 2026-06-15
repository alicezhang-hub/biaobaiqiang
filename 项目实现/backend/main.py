"""
智能校园表白墙 - FastAPI 后端（Supabase 版）
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

from api import router
from agents.agent_api import router as agent_router
from agents.chat_api import router as chat_router
from auth_api import router as auth_router

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Supabase 表已在控制台用 SQL 建好，无需 ORM create_all
    # demo 数据通过 `python init_supabase.py` 一次性灌入
    yield


app = FastAPI(
    title="智能校园表白墙",
    description="支持AI工作流的校园表白墙后端API",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/v1")
app.include_router(agent_router, prefix="/v1")
app.include_router(chat_router, prefix="/v1")
app.include_router(auth_router, prefix="/v1")

if os.path.exists(os.path.join(FRONTEND_DIR, "static")):
    app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")


@app.get("/")
async def root():
    frontend_index = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(frontend_index):
        return FileResponse(frontend_index)
    return {"message": "智能校园表白墙 API", "version": "2.0.0"}


@app.get("/ai-chat.html")
async def ai_chat_page():
    p = os.path.join(FRONTEND_DIR, "ai-chat.html")
    if os.path.exists(p):
        return FileResponse(p)
    raise HTTPException(404, "ai-chat.html not found")


@app.get("/profile.html")
async def profile_page():
    p = os.path.join(FRONTEND_DIR, "profile.html")
    if os.path.exists(p):
        return FileResponse(p)
    raise HTTPException(404, "profile.html not found")


@app.get("/login.html")
async def login_page():
    p = os.path.join(FRONTEND_DIR, "login.html")
    if os.path.exists(p):
        return FileResponse(p)
    raise HTTPException(404, "login.html not found")


@app.get("/auth.js")
async def auth_js():
    p = os.path.join(FRONTEND_DIR, "auth.js")
    if os.path.exists(p):
        return FileResponse(p, media_type="application/javascript")
    raise HTTPException(404, "auth.js not found")


@app.get("/config.js")
async def config_js():
    """前端运行时配置（API_BASE 等）"""
    p = os.path.join(FRONTEND_DIR, "config.js")
    if os.path.exists(p):
        return FileResponse(p, media_type="application/javascript")
    raise HTTPException(404, "config.js not found")


@app.get("/health")
async def health():
    return {"status": "healthy", "db": "supabase"}


if __name__ == "__main__":
    import uvicorn
    # Railway / Heroku / Render 通过 PORT 环境变量指定端口
    # 本地开发默认 8001
    port = int(os.environ.get("PORT", 8001))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
