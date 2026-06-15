"""
聊天模块的输入输出契约
所有 Worker 间通信、API 进出均使用这些 Pydantic 模型
"""
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class SentimentLabel(str, Enum):
    """情感标签"""
    POSITIVE = "positive"     # 积极
    NEUTRAL = "neutral"       # 中性
    LONELY = "lonely"         # 孤独
    ANXIOUS = "anxious"       # 焦虑
    SAD = "sad"               # 难过
    EXCITED = "excited"       # 兴奋
    ANGRY = "angry"           # 愤怒


class ChatIntent(str, Enum):
    """聊天意图分类"""
    CHITCHAT = "chitchat"               # 闲聊
    SEEK_COMPANION = "seek_companion"   # 找搭子/同伴
    SEEK_ADVICE = "seek_advice"         # 寻求建议
    EMOTIONAL_VENT = "emotional_vent"   # 情感宣泄
    SEARCH_POST = "search_post"         # 找帖子
    RECOMMEND = "recommend"             # 随便推荐
    GREETING = "greeting"               # 打招呼


class ChatMessage(BaseModel):
    """聊天消息"""
    role: str = Field(..., description="user / assistant / system")
    content: str = Field(..., description="消息内容")
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    """聊天请求"""
    user_id: Optional[str] = "demo_user"
    message: str = Field(..., min_length=1, max_length=1000)
    session_id: Optional[str] = Field(None, description="会话ID，不传则新建")
    history: Optional[List[ChatMessage]] = Field(default_factory=list, description="历史消息")
    stream: bool = Field(default=False, description="是否流式输出")
    db: Optional[Any] = Field(None, description="Supabase 客户端（注入用，API 层无需传）", exclude=True)


class SentimentResult(BaseModel):
    """情感分析结果"""
    label: SentimentLabel
    score: float = Field(..., ge=0.0, le=1.0, description="置信度")
    keywords: List[str] = Field(default_factory=list, description="情感关键词")
    need_empathy: bool = Field(default=False, description="是否需要共情回应")


class IntentResult(BaseModel):
    """意图解析结果"""
    primary_intent: ChatIntent
    confidence: float = Field(..., ge=0.0, le=1.0)
    entities: Dict[str, Any] = Field(default_factory=dict, description="实体识别结果")
    expanded_query: Optional[str] = Field(None, description="扩展后的查询")
    tags: List[str] = Field(default_factory=list, description="相关标签")
    post_type: Optional[str] = Field(None, description="帖子类型: share/confession/rant...")


class RecommendedPost(BaseModel):
    """推荐帖子卡片"""
    id: str
    title: Optional[str] = None
    content: str
    author: Optional[str] = None
    type: Optional[str] = None
    like_count: int = 0
    reason: Optional[str] = None  # 推荐理由


class ChatResponsePayload(BaseModel):
    """聊天回复正文"""
    text: str = Field(..., description="AI 的文字回复")
    emotion_emoji: str = "😊"
    suggestions: List[str] = Field(default_factory=list, description="用户可点击的后续问题")
    recommended_posts: List[RecommendedPost] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """聊天最终响应"""
    session_id: str
    status: str = "success"  # success / rejected / error
    error_message: Optional[str] = None
    sentiment: Optional[SentimentResult] = None
    intent: Optional[IntentResult] = None
    workers_used: List[str] = Field(default_factory=list)
    reply: Optional[ChatResponsePayload] = None
    latency_ms: float = 0.0


class ChatHistoryItem(BaseModel):
    """会话历史项"""
    session_id: str
    user_id: str
    messages: List[ChatMessage]
    created_at: str
    updated_at: str
