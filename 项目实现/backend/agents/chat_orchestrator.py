"""
聊天调度器 (Chat Orchestrator)
按以下流程协调 5 个 Agent:
  1. ContentModerator  - 敏感词检测（前置门）
  2. SentimentAnalyzer - 情感识别
  3. IntentParser      - 意图解析（与情感分析并行）
  4. SemanticSearcher / RecommendationEngine - 检索/推荐 (按需触发)
  5. ResponseComposer  - 汇总组织回复
"""
import asyncio
import time
import uuid
from typing import List

from .chat_contracts import (
    ChatRequest, ChatResponse, RecommendedPost,
    ChatIntent,
)
from .sentiment_analyzer import SentimentAnalyzer
from .intent_parser import IntentParser
from .response_composer import ResponseComposer
from .content_moderator import ContentModerator
from .semantic_searcher import SemanticSearcher
from .recommendation_engine import RecommendationEngine


class ChatOrchestrator:
    """聊天调度器"""

    def __init__(self, llm_client=None, db=None):
        self.db = db
        self.content_moderator = ContentModerator(llm_client)
        self.sentiment_analyzer = SentimentAnalyzer(llm_client)
        self.intent_parser = IntentParser(llm_client)
        self.response_composer = ResponseComposer(llm_client)
        self.semantic_searcher = SemanticSearcher(llm_client)
        self.recommendation_engine = RecommendationEngine(llm_client)

    async def process(self, request: ChatRequest) -> ChatResponse:
        start = time.time()
        session_id = request.session_id or f"chat_{uuid.uuid4().hex[:12]}"
        workers_used: List[str] = []
        db = request.db or self.db  # 优先用 request 自带 db

        # 1) 前置门：敏感词检测
        mod_resp = await self.content_moderator.execute(
            task_id=str(uuid.uuid4()),
            payload={"content": request.message}
        )
        mod_output = mod_resp.output or {}
        if mod_output.get("approved") is False:
            flags = mod_output.get("flags", [])
            return ChatResponse(
                session_id=session_id,
                status="rejected",
                error_message=f"消息包含敏感内容：{','.join(flags)[:80]}",
                workers_used=["content_moderator"],
                latency_ms=round((time.time() - start) * 1000, 2)
            )
        workers_used.append("content_moderator")

        # 2) 并行：情感分析 + 意图解析
        sentiment, intent = await asyncio.gather(
            self.sentiment_analyzer.analyze(request.message),
            self.intent_parser.parse(request.message),
        )
        workers_used.extend(["sentiment_analyzer", "intent_parser"])

        # 3) 按意图触发检索 / 推荐
        recommended_posts: List[RecommendedPost] = []
        needs_search = intent.primary_intent in {
            ChatIntent.SEEK_COMPANION, ChatIntent.SEARCH_POST,
            ChatIntent.EMOTIONAL_VENT, ChatIntent.RECOMMEND
        }
        needs_recommend = intent.primary_intent == ChatIntent.RECOMMEND

        # 决定要搜索/推荐的目标 post_type（自由输入 → 依赖 intent.post_type 推断）
        target_post_type = intent.post_type

        if needs_search and db:
            search_query = intent.expanded_query or request.message
            search_resp = await self.semantic_searcher.execute(
                task_id=str(uuid.uuid4()),
                payload={
                    "query": search_query,
                    "top_k": 5,
                    "post_type": target_post_type,
                    "db": db,
                }
            )
            workers_used.append("semantic_searcher")
            for item in (search_resp.output or {}).get("results", [])[:3]:
                meta = item.get("metadata") or {}
                # 把真实 id 优先用 metadata 里的 real_id，否则退回 post_id
                real_id = str(meta.get("real_id") or item.get("post_id"))
                author = self._lookup_nickname(db, meta.get("author_id"))
                # 推荐理由：合并命中关键词 + 类型
                matched = meta.get("matched_keywords") or []
                if matched:
                    reason = "命中「" + "、".join(matched[:2]) + "」"
                elif target_post_type:
                    reason = f"与你的「{target_post_type}」话题相关"
                else:
                    reason = "与你的话题相关"
                recommended_posts.append(RecommendedPost(
                    id=real_id,
                    content=item.get("content", "")[:120],
                    author=author,
                    type=item.get("post_type", ""),
                    like_count=meta.get("like_count", 0),
                    reason=reason
                ))

        if needs_recommend and len(recommended_posts) < 3 and db:
            rec_resp = await self.recommendation_engine.execute(
                task_id=str(uuid.uuid4()),
                payload={
                    "user_id": request.user_id or "demo_user",
                    "top_k": 3,
                    "post_type": target_post_type,
                    "reason_hint": "与你刚才说的相关",
                    "db": db,
                }
            )
            workers_used.append("recommendation_engine")
            for item in (rec_resp.output or {}).get("recommendations", [])[:3 - len(recommended_posts)]:
                real_id = str(item.get("post_id") or uuid.uuid4())
                recommended_posts.append(RecommendedPost(
                    id=real_id,
                    content=item.get("title", "推荐内容")[:120] or item.get("content", "推荐内容")[:120],
                    author="系统推荐",
                    type=item.get("type", target_post_type or "share"),
                    like_count=item.get("like_count", 0),
                    reason=item.get("reason", "猜你喜欢")
                ))

        # 4) 闲聊/打招呼/建议时给个轻推荐
        if not recommended_posts and intent.primary_intent in {
            ChatIntent.CHITCHAT, ChatIntent.GREETING, ChatIntent.SEEK_ADVICE
        } and db:
            rec_resp = await self.recommendation_engine.execute(
                task_id=str(uuid.uuid4()),
                payload={
                    "user_id": request.user_id or "demo_user",
                    "top_k": 1,
                    "post_type": None,
                    "reason_hint": "或许你会喜欢",
                    "db": db,
                }
            )
            if (rec_resp.output or {}).get("recommendations"):
                workers_used.append("recommendation_engine")
                item = rec_resp.output["recommendations"][0]
                real_id = str(item.get("post_id") or uuid.uuid4())
                recommended_posts.append(RecommendedPost(
                    id=real_id,
                    content=item.get("title", "推荐内容")[:120] or item.get("content", "推荐内容")[:120],
                    author="系统推荐",
                    type=item.get("type", "share"),
                    like_count=item.get("like_count", 0),
                    reason=item.get("reason", "或许你会喜欢")
                ))

        # 5) 组织回复
        reply = self.response_composer.compose(sentiment, intent, recommended_posts)
        workers_used.append("response_composer")

        return ChatResponse(
            session_id=session_id,
            status="success",
            sentiment=sentiment,
            intent=intent,
            workers_used=workers_used,
            reply=reply,
            latency_ms=round((time.time() - start) * 1000, 2),
        )

    def _lookup_nickname(self, db, author_id: str) -> str:
        if not db or not author_id:
            return "匿名"
        try:
            r = db.table("users").select("nickname").eq("id", author_id).execute()
            if r.data:
                return r.data[0].get("nickname") or "用户"
        except Exception:
            pass
        return "用户"
