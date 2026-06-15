"""
AI 聊天 API
"""
from typing import Dict, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .chat_contracts import ChatRequest, ChatResponse, ChatMessage
from .chat_orchestrator import ChatOrchestrator


router = APIRouter(prefix="/chat", tags=["AI-Chat"])

# 单例
_orchestrator: ChatOrchestrator = None
# 简易内存会话存储
_sessions: Dict[str, List[ChatMessage]] = {}


def get_orchestrator() -> ChatOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ChatOrchestrator()
    return _orchestrator


@router.post("/send", response_model=ChatResponse)
async def chat_send(request: ChatRequest):
    """发送聊天消息"""
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    orch = get_orchestrator()
    response = await orch.process(request)

    # 记录会话历史
    sid = response.session_id
    if sid not in _sessions:
        _sessions[sid] = []
    _sessions[sid].append(ChatMessage(role="user", content=request.message))
    if response.status == "success" and response.reply:
        _sessions[sid].append(ChatMessage(
            role="assistant",
            content=response.reply.text,
        ))
    # 限制历史长度
    if len(_sessions[sid]) > 50:
        _sessions[sid] = _sessions[sid][-50:]

    return response


@router.get("/history")
async def chat_history(session_id: str, limit: int = 20):
    """获取聊天历史"""
    msgs = _sessions.get(session_id, [])
    return {
        "session_id": session_id,
        "messages": msgs[-limit:],
        "count": len(msgs)
    }


@router.post("/clear")
async def chat_clear(session_id: str):
    """清空会话"""
    if session_id in _sessions:
        _sessions.pop(session_id)
    return {"session_id": session_id, "cleared": True}


@router.get("/health")
async def chat_health():
    """聊天服务健康检查"""
    return {
        "status": "healthy",
        "agents": [
            "content_moderator",
            "sentiment_analyzer",
            "intent_parser",
            "semantic_searcher",
            "recommendation_engine",
            "response_composer",
        ],
        "active_sessions": len(_sessions)
    }
