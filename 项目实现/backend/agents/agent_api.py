"""
Multi-Agent API 接口
提供 HTTP 接口调用 Orchestrator
"""

from fastapi import APIRouter, HTTPException
from .contracts import UserRequest, OrchestratorResponse
from .orchestrator import Orchestrator

router = APIRouter(prefix="/agent", tags=["Multi-Agent"])

# 初始化 Orchestrator
_orchestrator = None


def get_orchestrator():
    global _orchestrator
    if _orchestrator is None:
        # 实际项目中应传入真实的 LLMClient
        # from llm_client import LLMClient
        # _orchestrator = Orchestrator(llm_client=LLMClient())
        _orchestrator = Orchestrator(llm_client=None)
    return _orchestrator


@router.post("/query", response_model=OrchestratorResponse)
async def agent_query(request: UserRequest):
    """
    Multi-Agent 查询接口

    示例请求:
    {
        "query": "表白",
        "request_type": "search",
        "user_id": "user123"
    }
    """
    orch = get_orchestrator()
    response = await orch.process(request)

    if response.status == "error":
        raise HTTPException(status_code=500, detail=response.error_message)

    return response


@router.get("/health")
async def agent_health():
    """健康检查"""
    return {
        "status": "healthy",
        "workers": ["content_moderator", "semantic_searcher", "recommendation_engine"]
    }
