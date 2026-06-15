"""
API 路由（Supabase 版）
原 SQLAlchemy 版本：所有 db.query/add/commit 全部改为 supabase PostgREST。
业务行为保持不变。
"""

import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from supabase import Client

from database import get_db
from schemas import (
    UserResponse, UserBase,
    PostCreate, LoginRequest, LoginResponse,
    MessageCreate,
)
from workflow import AIWorkflow
from tools import ToolRouter
from agents.chat_orchestrator import ChatOrchestrator
from agents.chat_contracts import ChatRequest

router = APIRouter()


# =================== 工具函数 ===================

def _user_row_to_response(u: dict) -> UserResponse:
    return UserResponse(
        id=u["id"],
        nickname=u.get("nickname"),
        avatar=u.get("avatar"),
        gender=u.get("gender") or 0,
        bio=u.get("bio"),
        college=u.get("college"),
        grade=u.get("grade"),
        is_blocked=bool(u.get("is_blocked")),
        created_at=u.get("created_at") or "",
    )


def _post_with_author(p: dict, author: Optional[dict], is_liked: bool = False) -> dict:
    return {
        "id": p["id"],
        "author": {
            "id": author["id"] if author else None,
            "nickname": author.get("nickname") if author else "匿名",
            "avatar": author.get("avatar") if author else "/default-avatar.png",
        },
        "content": p.get("content"),
        "type": p.get("type"),
        "tags": p.get("tags") or [],
        "media_urls": p.get("media_urls") or [],
        "like_count": p.get("like_count") or 0,
        "comments": p.get("comments") or [],
        "is_liked": is_liked,
        "is_anonymous": bool(p.get("is_anonymous")),
        "created_at": p.get("created_at"),
    }


def _now_iso() -> str:
    return datetime.now().isoformat()


# =================== 用户 ===================

@router.post("/user/login", response_model=LoginResponse)
async def login(request: LoginRequest, db: Client = Depends(get_db)):
    """登录（保留 demo openid 流程，确保旧 demo_token 兼容）"""
    openid = request.code or f"demo_openid_{uuid.uuid4().hex[:8]}"

    res = db.table("users").select("*").eq("openid", openid).execute()
    if res.data:
        user = res.data[0]
    else:
        insert = db.table("users").insert({
            "openid": openid,
            "nickname": f"用户_{uuid.uuid4().hex[:4]}",
            "avatar": "/default-avatar.png",
            "created_at": _now_iso(),
        }).execute()
        user = insert.data[0]

    token = f"demo_token_{user['id']}"
    return LoginResponse(
        user_id=user["id"],
        token=token,
        user=_user_row_to_response(user),
    )


@router.get("/user/info", response_model=UserResponse)
async def get_user_info(user_id: str, db: Client = Depends(get_db)):
    res = db.table("users").select("*").eq("id", user_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="用户不存在")
    return _user_row_to_response(res.data[0])


@router.put("/user/info", response_model=UserResponse)
async def update_user_info(user_id: str, info: UserBase, db: Client = Depends(get_db)):
    patch = {k: v for k, v in info.model_dump().items() if v is not None}
    if not patch:
        res = db.table("users").select("*").eq("id", user_id).execute()
    else:
        res = db.table("users").update(patch).eq("id", user_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="用户不存在")
    return _user_row_to_response(res.data[0])


# =================== 帖子 ===================

@router.get("/posts", response_model=dict)
async def get_posts(
    page: int = 1,
    page_size: int = 20,
    type: Optional[str] = None,
    keyword: Optional[str] = None,
    author_id: Optional[str] = None,
    db: Client = Depends(get_db),
):
    """获取帖子列表（多 Agent 增强检索）"""
    if keyword and keyword.strip():
        from agents.query_enhancer import QueryEnhancer
        from agents.reranker import Reranker

        enhancer = QueryEnhancer()
        enhanced = enhancer.enhance(keyword)

        tool_router = ToolRouter(db)
        base_params = {
            "table": "posts",
            "conditions": {"status": 1},
            "order_by": {"field": "created_at", "direction": "DESC"},
            "limit": 100,
        }
        if type:
            base_params["conditions"]["type"] = type
        elif enhanced.post_type_hint:
            base_params["conditions"]["type"] = enhanced.post_type_hint

        seen = set()
        all_posts = []
        for kw in enhanced.expanded_keywords[:6]:
            p = dict(base_params)
            p["conditions"] = dict(base_params["conditions"], content_like=kw)
            tool_result = await tool_router.execute({"tool": "database_query", "params": p})
            for post in tool_result.get("rows", []):
                if post.get("id") not in seen:
                    seen.add(post.get("id"))
                    all_posts.append(post)

        # 多 Agent 重排序
        reranked = Reranker.rerank(all_posts, keyword)
        start = (page - 1) * page_size
        items = reranked[start:start + page_size]

        return {
            "code": 0,
            "message": "success",
            "data": {
                "list": items,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total": len(all_posts),
                    "total_pages": (len(all_posts) + page_size - 1) // page_size,
                },
                "search_meta": {
                    "enhanced": True,
                    "expanded_keywords": enhanced.expanded_keywords,
                    "related_tags": enhanced.related_tags,
                    "post_type_hint": enhanced.post_type_hint,
                    "rewrite": enhanced.rewrite,
                },
            },
        }

    # 普通列表
    q = db.table("posts").select("*").eq("status", 1)
    if type:
        q = q.eq("type", type)
    if author_id:
        q = q.eq("author_id", author_id)

    total_res = q.execute()
    total = len(total_res.data or [])
    posts_res = (
        q.order("created_at", desc=True)
        .range((page - 1) * page_size, page * page_size - 1)
        .execute()
    )
    posts = posts_res.data or []

    # 批量取作者
    author_ids = list({p["author_id"] for p in posts if p.get("author_id")})
    authors = {}
    if author_ids:
        ar = db.table("users").select("id,nickname,avatar").in_("id", author_ids).execute()
        authors = {u["id"]: u for u in (ar.data or [])}

    items = [_post_with_author(p, authors.get(p.get("author_id"))) for p in posts]

    return {
        "code": 0,
        "message": "success",
        "data": {
            "list": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size,
            },
            "search_meta": {"enhanced": False},
        },
    }


@router.post("/posts", response_model=dict)
async def create_post(post: PostCreate, author_id: str, db: Client = Depends(get_db)):
    """发布帖子"""
    u = db.table("users").select("id").eq("id", author_id).execute()
    if not u.data:
        raise HTTPException(status_code=404, detail="用户不存在")

    insert = db.table("posts").insert({
        "author_id": author_id,
        "content": post.content,
        "type": post.type,
        "media_urls": post.media_urls or [],
        "tags": post.tags or [],
        "is_anonymous": post.is_anonymous,
        "status": 1,
        "like_count": 0,
        "comments": [],
        "created_at": _now_iso(),
    }).execute()
    new_post = insert.data[0]

    return {
        "code": 0,
        "message": "success",
        "data": {
            "post_id": new_post["id"],
            "status": "approved",
            "created_at": new_post.get("created_at"),
        },
    }


@router.put("/posts/{post_id}", response_model=dict)
async def update_post(post_id: str, post: PostCreate, user_id: str, db: Client = Depends(get_db)):
    """编辑帖子（仅作者本人）"""
    pr = db.table("posts").select("author_id").eq("id", post_id).execute()
    if not pr.data:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if pr.data[0]["author_id"] != user_id:
        raise HTTPException(status_code=403, detail="只能编辑自己的帖子")
    db.table("posts").update({
        "content": post.content,
        "type": post.type,
        "media_urls": post.media_urls or [],
        "tags": post.tags or [],
        "is_anonymous": post.is_anonymous,
        "updated_at": _now_iso(),
    }).eq("id", post_id).execute()
    return {"code": 0, "message": "success", "data": {"post_id": post_id, "updated": True}}


@router.get("/posts/{post_id}", response_model=dict)
async def get_post(post_id: str, user_id: Optional[str] = None, db: Client = Depends(get_db)):
    pr = db.table("posts").select("*").eq("id", post_id).eq("status", 1).execute()
    if not pr.data:
        raise HTTPException(status_code=404, detail="帖子不存在")
    p = pr.data[0]

    author = None
    if p.get("author_id"):
        ar = db.table("users").select("id,nickname,avatar").eq("id", p["author_id"]).execute()
        author = (ar.data or [None])[0]

    is_liked = False
    if user_id:
        lr = db.table("likes").select("id").eq("user_id", user_id).eq("post_id", post_id).execute()
        is_liked = bool(lr.data)

    return {
        "code": 0,
        "message": "success",
        "data": _post_with_author(p, author, is_liked),
    }


@router.delete("/posts/{post_id}", response_model=dict)
async def delete_post(post_id: str, user_id: str, db: Client = Depends(get_db)):
    pr = db.table("posts").select("author_id").eq("id", post_id).execute()
    if not pr.data:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if pr.data[0]["author_id"] != user_id:
        raise HTTPException(status_code=403, detail="只能删除自己的帖子")
    db.table("posts").delete().eq("id", post_id).execute()
    return {"code": 0, "message": "success", "data": {"post_id": post_id, "deleted": True}}


@router.post("/posts/{post_id}/like", response_model=dict)
async def like_post(post_id: str, user_id: str, db: Client = Depends(get_db)):
    pr = db.table("posts").select("like_count").eq("id", post_id).execute()
    if not pr.data:
        raise HTTPException(status_code=404, detail="帖子不存在")
    cur = pr.data[0].get("like_count") or 0

    lr = db.table("likes").select("id").eq("user_id", user_id).eq("post_id", post_id).execute()
    if lr.data:
        return {"code": 0, "message": "success", "data": {"is_liked": True, "like_count": cur}}

    db.table("likes").insert({
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "post_id": post_id,
        "created_at": _now_iso(),
    }).execute()
    new_count = cur + 1
    db.table("posts").update({"like_count": new_count}).eq("id", post_id).execute()
    return {"code": 0, "message": "success", "data": {"is_liked": True, "like_count": new_count}}


@router.delete("/posts/{post_id}/like", response_model=dict)
async def unlike_post(post_id: str, user_id: str, db: Client = Depends(get_db)):
    pr = db.table("posts").select("like_count").eq("id", post_id).execute()
    if not pr.data:
        raise HTTPException(status_code=404, detail="帖子不存在")
    cur = pr.data[0].get("like_count") or 0

    lr = db.table("likes").select("id").eq("user_id", user_id).eq("post_id", post_id).execute()
    if lr.data:
        db.table("likes").delete().eq("user_id", user_id).eq("post_id", post_id).execute()
        new_count = max(0, cur - 1)
        db.table("posts").update({"like_count": new_count}).eq("id", post_id).execute()
        return {"code": 0, "message": "success", "data": {"is_liked": False, "like_count": new_count}}

    return {"code": 0, "message": "success", "data": {"is_liked": False, "like_count": cur}}


@router.post("/posts/{post_id}/comments", response_model=dict)
async def add_comment(post_id: str, request: dict, db: Client = Depends(get_db)):
    pr = db.table("posts").select("comments").eq("id", post_id).execute()
    if not pr.data:
        raise HTTPException(status_code=404, detail="帖子不存在")

    user_id = request.get("user_id")
    content = request.get("content")
    parent_id = request.get("parent_id")
    if not user_id or not content:
        raise HTTPException(status_code=400, detail="缺少必要参数")

    ur = db.table("users").select("id,nickname").eq("id", user_id).execute()
    if not ur.data:
        raise HTTPException(status_code=404, detail="用户不存在")
    user = ur.data[0]

    comments = pr.data[0].get("comments") or []
    new_comment = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "nickname": user.get("nickname"),
        "content": content,
        "parent_id": parent_id,
        "created_at": _now_iso(),
    }
    comments.append(new_comment)
    db.table("posts").update({"comments": comments}).eq("id", post_id).execute()
    return {"code": 0, "message": "success", "data": new_comment}


# =================== 私聊 ===================

@router.post("/messages", response_model=dict)
async def send_message(msg: MessageCreate, sender_id: str, db: Client = Depends(get_db)):
    s = db.table("users").select("id").eq("id", sender_id).execute()
    r = db.table("users").select("id").eq("id", msg.receiver_id).execute()
    if not s.data or not r.data:
        raise HTTPException(status_code=404, detail="用户不存在")

    insert = db.table("messages").insert({
        "id": str(uuid.uuid4()),
        "sender_id": sender_id,
        "receiver_id": msg.receiver_id,
        "content": msg.content,
        "msg_type": msg.msg_type or "text",
        "is_read": False,
        "created_at": _now_iso(),
    }).execute()
    new_msg = insert.data[0]
    return {
        "code": 0,
        "message": "success",
        "data": {
            "id": new_msg["id"],
            "sender_id": new_msg["sender_id"],
            "receiver_id": new_msg["receiver_id"],
            "content": new_msg["content"],
            "msg_type": new_msg.get("msg_type"),
            "is_read": bool(new_msg.get("is_read")),
            "created_at": new_msg.get("created_at"),
        },
    }


@router.get("/messages/{user_id}", response_model=dict)
async def get_messages(
    user_id: str,
    other_user_id: str,
    page: int = 1,
    page_size: int = 50,
    db: Client = Depends(get_db),
):
    # 用 or 过滤两人对话，PostgREST 用 or_(filter1, filter2)
    res = (
        db.table("messages")
        .select("*")
        .or_(f"and(sender_id.eq.{user_id},receiver_id.eq.{other_user_id}),"
             f"and(sender_id.eq.{other_user_id},receiver_id.eq.{user_id})")
        .order("created_at", desc=True)
        .limit(page_size)
        .execute()
    )
    items = [{
        "id": m["id"],
        "sender_id": m["sender_id"],
        "receiver_id": m["receiver_id"],
        "content": m["content"],
        "msg_type": m.get("msg_type"),
        "is_read": bool(m.get("is_read")),
        "created_at": m.get("created_at"),
    } for m in (res.data or [])]
    return {
        "code": 0,
        "message": "success",
        "data": {
            "list": items,
            "pagination": {"page": page, "page_size": page_size, "total": len(items)},
        },
    }


# =================== AI 工作流 ===================

@router.get("/ai/workflow")
async def ai_workflow(query: str, user_id: Optional[str] = None, db: Client = Depends(get_db)):
    try:
        workflow = AIWorkflow()
        result = await workflow.execute(query, {"user_id": user_id, "db": db})

        intent = result["intent"]
        optimized = result["optimized"]
        log = result["log"]

        keywords = intent.get("entities", {}).get("keywords", [])
        synonyms = intent.get("entities", {}).get("synonyms", [])
        all_search_terms = intent.get("entities", {}).get("all_search_terms", keywords + synonyms)
        post_type = intent.get("entities", {}).get("type", "share")

        posts = []
        if intent.get("action") == "search" and all_search_terms:
            tool_router = ToolRouter(db)
            original_keywords = keywords[:5]
            expanded_keywords = [k for k in all_search_terms if k not in original_keywords][:10]

            all_posts = []
            seen = set()
            for kw in original_keywords:
                r = await tool_router.execute({
                    "tool": "database_query",
                    "params": {
                        "table": "posts",
                        "conditions": {"content_like": kw},
                        "order_by": {"field": "created_at", "direction": "DESC"},
                        "limit": 20,
                    },
                })
                for post in r.get("rows", []):
                    if post.get("id") not in seen:
                        seen.add(post.get("id"))
                        post["_match_type"] = "original"
                        all_posts.append(post)

            if len(all_posts) < 10:
                for kw in expanded_keywords:
                    if len(all_posts) >= 15:
                        break
                    r = await tool_router.execute({
                        "tool": "database_query",
                        "params": {
                            "table": "posts",
                            "conditions": {"content_like": kw},
                            "order_by": {"field": "created_at", "direction": "DESC"},
                            "limit": 10,
                        },
                    })
                    for post in r.get("rows", []):
                        if post.get("id") not in seen:
                            seen.add(post.get("id"))
                            post["_match_type"] = "expanded"
                            all_posts.append(post)

            for post in all_posts:
                score = calculate_smart_relevance(
                    post, original_keywords, expanded_keywords, post_type
                )
                post["_relevance_score"] = score

            all_posts.sort(key=lambda x: x.get("_relevance_score", 0), reverse=True)

            if post_type and post_type != "share":
                type_posts = [p for p in all_posts if p.get("_relevance_score", 0) >= 3.0]
                other_posts = [p for p in all_posts if p.get("_relevance_score", 0) < 3.0]
                posts = type_posts[:12] + other_posts[:(8 - min(len(type_posts), 12))]
            else:
                posts = all_posts[:15]

            for post in posts:
                post.pop("_relevance_score", None)

        elif intent.get("action") == "search" and not keywords:
            tool_router = ToolRouter(db)
            r = await tool_router.execute({
                "tool": "database_query",
                "params": {
                    "table": "posts",
                    "conditions": {},
                    "order_by": {"field": "created_at", "direction": "DESC"},
                    "limit": 10,
                },
            })
            if r.get("status") == "success":
                posts = r.get("rows", [])

        return {
            "code": 0,
            "message": "success",
            "data": {
                "query": query,
                "intent": intent,
                "optimized_sql": optimized.get("optimized_code", ""),
                "optimizations": optimized.get("optimizations", []),
                "posts": posts,
                "execution_log": log,
                "search_stats": {
                    "keywords_used": keywords,
                    "post_type_filter": post_type,
                    "total_results": len(posts),
                },
            },
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "code": 500,
            "message": f"AI workflow error: {str(e)}",
            "data": {
                "query": query,
                "intent": {"intent_type": "error", "entities": {}, "action": "error", "confidence": 0},
                "optimized": {"optimized_code": "", "optimizations": []},
                "posts": [],
                "execution_log": [{"error": str(e)}],
                "search_stats": {},
            },
        }


# =================== AI 聊天（5 Agent 协同） ===================

@router.post("/chat/send", response_model=dict)
async def chat_send(
    body: dict,
    db: Client = Depends(get_db),
):
    """
    聊天接口：5 Agent 协同
    body = { user_id, message, session_id? }
    """
    user_id = (body.get("user_id") or "demo_user").strip() or "demo_user"
    message = (body.get("message") or "").strip()
    session_id = body.get("session_id") or None

    if not message:
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    try:
        orchestrator = ChatOrchestrator(db=db)
        req = ChatRequest(
            user_id=user_id,
            message=message,
            session_id=session_id,
        )
        # 注入 db（field 标记 exclude=True，但仍可属性赋值）
        req.db = db
        resp = await orchestrator.process(req)

        return {
            "status": resp.status,
            "session_id": resp.session_id,
            "user_id": user_id,
            "error_message": resp.error_message,
            "sentiment": resp.sentiment.dict() if resp.sentiment else None,
            "intent": resp.intent.dict() if resp.intent else None,
            "workers_used": resp.workers_used,
            "reply": resp.reply.dict() if resp.reply else None,
            "latency_ms": resp.latency_ms,
        }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "session_id": session_id,
            "user_id": user_id,
            "error_message": f"服务器开小差了：{str(e)[:120]}",
            "reply": {
                "text": "抱歉，刚刚没处理过来，能再说一次吗？",
                "emotion_emoji": "😢",
                "suggestions": ["推荐点好吃的", "推荐学习贴", "随便看看"],
                "recommended_posts": [],
            },
            "workers_used": [],
        }


@router.post("/chat/clear", response_model=dict)
async def chat_clear(body: dict = None):
    """
    清空会话（前端用以"新会话"按钮）。
    后端目前不持久化 session 状态（只返回确认）。
    """
    return {"status": "success", "message": "session cleared"}


def calculate_smart_relevance(post, original_keywords, expanded_keywords, expected_type) -> float:
    score = 0.0
    if not original_keywords and not expanded_keywords:
        return score
    content = (post.get("content", "") or "")
    post_type = post.get("type", "")

    original_matches = 0
    for kw in original_keywords:
        if kw and kw in content:
            count = content.count(kw)
            score += count * 4.0
            original_matches += count
            if content.startswith(kw):
                score += 3.0
    if original_matches >= 2:
        score += 5.0
    elif original_matches == 1:
        score += 2.0

    expanded_matches = 0
    for kw in (expanded_keywords or [])[:8]:
        if kw and len(kw) >= 2 and kw in content:
            count = content.count(kw)
            score += count * 1.0
            expanded_matches += 1
    score += min(expanded_matches * 0.5, 3.0)

    if post_type == expected_type:
        score += 2.0
    elif expected_type == "activity" and post_type in ["share", "activity"]:
        score += 1.0

    like_count = post.get("like_count", 0) or 0
    if like_count > 100:
        score += 1.5
    elif like_count > 50:
        score += 1.0

    comments = post.get("comments", []) or []
    if len(comments) > 10:
        score += 1.0

    return round(score, 2)


def calculate_relevance_score(post: dict, current_keyword: str, all_keywords: list) -> float:
    score = 0.0
    content = post.get("content", "") or ""
    tags = post.get("tags", []) or []
    score += content.count(current_keyword) * 2.0
    for tag in tags:
        if tag and current_keyword in tag:
            score += 3.0
    if content.startswith(current_keyword):
        score += 5.0
    score += sum(1 for kw in all_keywords if kw in content) * 1.5
    like_count = post.get("like_count", 0) or 0
    score += min(like_count / 50.0, 2.0)
    comments = post.get("comments", []) or []
    score += min(len(comments) / 20.0, 1.5)
    return round(score, 2)
