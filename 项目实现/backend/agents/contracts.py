"""
Multi-Agent 输入/输出契约定义
ADR-006: Supervisor拓扑架构
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from enum import Enum


# ==================== 任务类型枚举 ====================

class TaskType(str, Enum):
    """任务类型枚举"""
    MODERATION = "moderation"
    SEARCH = "search"
    RECOMMEND = "recommend"
    UNKNOWN = "unknown"


class WorkerType(str, Enum):
    """Worker类型枚举"""
    CONTENT_MODERATOR = "content_moderator"
    SEMANTIC_SEARCHER = "semantic_searcher"
    RECOMMENDATION_ENGINE = "recommendation_engine"


# ==================== Orchestrator 输入/输出 ====================

class UserRequest(BaseModel):
    """用户请求输入契约"""
    query: str = Field(..., description="用户输入文本")
    context: Dict[str, Any] = Field(default_factory=dict, description="上下文信息")
    request_type: Optional[str] = Field(None, description="可选：post/search/recommend")
    user_id: Optional[str] = Field(None, description="用户ID")


class SubTask(BaseModel):
    """子任务定义"""
    task_id: str = Field(..., description="子任务ID")
    task_type: TaskType = Field(..., description="任务类型")
    worker_type: WorkerType = Field(..., description="目标Worker")
    payload: Dict[str, Any] = Field(..., description="任务数据")
    priority: int = Field(default=1, description="优先级 1-5")


class OrchestratorResponse(BaseModel):
    """Orchestrator输出契约"""
    status: str = Field(..., description="success/error")
    result: Dict[str, Any] = Field(default_factory=dict, description="汇总后的最终结果")
    workers_used: List[WorkerType] = Field(default_factory=list, description="使用的Worker列表")
    latency_ms: float = Field(default=0.0, description="总耗时(毫秒)")
    error_message: Optional[str] = Field(None, description="错误信息")


# ==================== ContentModerator 输入/输出 ====================

class ModerationInput(BaseModel):
    """内容审核Worker输入契约"""
    content: str = Field(..., description="待审核内容")
    post_type: str = Field(default="表白", description="帖子类型")
    user_id: str = Field(default="anonymous", description="发布者ID")


class ModerationOutput(BaseModel):
    """内容审核Worker输出契约"""
    approved: bool = Field(..., description="是否通过审核")
    confidence: float = Field(..., ge=0.0, le=1.0, description="审核置信度 0-1")
    flags: List[str] = Field(default_factory=list, description="标记的问题列表")
    suggestion: Optional[str] = Field(None, description="修改建议")
    worker_type: WorkerType = Field(default=WorkerType.CONTENT_MODERATOR)


# ==================== SemanticSearcher 输入/输出 ====================

class SearchInput(BaseModel):
    """语义搜索Worker输入契约"""
    query: str = Field(..., description="搜索关键词")
    filters: Dict[str, Any] = Field(default_factory=dict, description="筛选条件")
    top_k: int = Field(default=10, description="返回数量上限")


class SearchResult(BaseModel):
    """单个搜索结果"""
    post_id: int = Field(..., description="帖子ID")
    title: str = Field(..., description="标题")
    content: str = Field(..., description="内容摘要")
    score: float = Field(..., description="相关性得分")
    post_type: str = Field(..., description="帖子类型")


class SearchOutput(BaseModel):
    """语义搜索Worker输出契约"""
    results: List[SearchResult] = Field(default_factory=list, description="搜索结果列表")
    scores: List[float] = Field(default_factory=list, description="相关性得分列表")
    expanded_query: str = Field(..., description="扩展后的查询词")
    total_count: int = Field(default=0, description="总匹配数")
    worker_type: WorkerType = Field(default=WorkerType.SEMANTIC_SEARCHER)


# ==================== RecommendationEngine 输入/输出 ====================

class RecommendInput(BaseModel):
    """推荐Worker输入契约"""
    user_id: str = Field(..., description="用户ID")
    preferences: Dict[str, Any] = Field(default_factory=dict, description="用户偏好设置")
    context: Dict[str, Any] = Field(default_factory=dict, description="当前上下文")


class RecommendItem(BaseModel):
    """单个推荐项"""
    post_id: int = Field(..., description="帖子ID")
    title: str = Field(..., description="标题")
    reason: str = Field(..., description="推荐理由")
    score: float = Field(..., description="推荐得分")


class RecommendOutput(BaseModel):
    """推荐Worker输出契约"""
    recommendations: List[RecommendItem] = Field(default_factory=list, description="推荐帖子列表")
    reasons: List[str] = Field(default_factory=list, description="推荐理由列表")
    diversity_score: float = Field(default=0.0, description="推荐多样性得分")
    worker_type: WorkerType = Field(default=WorkerType.RECOMMENDATION_ENGINE)


# ==================== Worker通用响应 ====================

class WorkerResponse(BaseModel):
    """Worker通用响应包装"""
    success: bool = Field(..., description="执行是否成功")
    task_id: str = Field(..., description="任务ID")
    worker_type: WorkerType = Field(..., description="Worker类型")
    output: Optional[Dict[str, Any]] = Field(None, description="输出数据")
    error: Optional[str] = Field(None, description="错误信息")
    latency_ms: float = Field(default=0.0, description="执行耗时")
