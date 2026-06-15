"""
SemanticSearcher Worker
负责从 Supabase 真查语义相关帖子（不再 mock）

输入 payload:
  - query:  str / list[str]   关键词/查询（中文/英文均可，逗号或列表分隔）
  - top_k:  int               返回条数（默认 5）
  - post_type: str            可选，限定 type（confession/share/activity/lost/rant/...）
  - db:     Client            Supabase 客户端（由调用方注入）
"""
import time
from typing import Dict, Any, List, Optional
from .contracts import (
    WorkerResponse, WorkerType,
    SearchInput, SearchOutput, SearchResult
)
from .base_worker import BaseWorker


class SemanticSearcher(BaseWorker):

    def get_worker_type(self) -> WorkerType:
        return WorkerType.SEMANTIC_SEARCHER

    async def execute(self, task_id: str, payload: Dict[str, Any]) -> WorkerResponse:
        start = time.time()
        try:
            input_data = SearchInput(**{k: v for k, v in payload.items() if k in SearchInput.__fields__})
        except Exception as e:
            return self._create_response(task_id, None, f"输入解析失败: {e}")

        db = payload.get("db")
        query_raw = payload.get("query") or input_data.query
        top_k = int(payload.get("top_k") or input_data.top_k or 5)
        post_type: Optional[str] = payload.get("post_type")

        # 拆词
        if isinstance(query_raw, str):
            keywords = [k.strip() for k in query_raw.replace("，", ",").split(",") if k.strip()]
        elif isinstance(query_raw, (list, tuple)):
            keywords = [str(k).strip() for k in query_raw if str(k).strip()]
        else:
            keywords = [str(query_raw)] if query_raw else []

        # 没 db 或没关键词 → 退化为按时间倒序
        if not db or not keywords:
            return self._create_response(task_id, {
                "results": [],
                "scores": [],
                "expanded_query": ",".join(keywords) if keywords else "",
                "total_count": 0,
                "mode": "empty",
            }, None, (time.time() - start) * 1000)

        # 1) 扩展词（同义词简单替换）
        keywords = self._expand(keywords)

        # 2) 每个关键词查一次 Supabase，按 content ilike
        seen = {}
        for kw in keywords:
            try:
                q = db.table("posts").select("id,content,type,tags,like_count,author_id,created_at").eq("status", 1)
                if post_type:
                    q = q.eq("type", post_type)
                # PostgREST: or=(content.ilike.*kw*,tags.cs.{kw})
                # 简化：content.ilike
                q = q.ilike("content", f"%{kw}%")
                q = q.order("like_count", desc=True).limit(top_k * 2)
                res = q.execute()
                for row in (res.data or []):
                    pid = row.get("id")
                    if pid in seen:
                        seen[pid]["_match_kw"].add(kw)
                        seen[pid]["_match_n"] += 1
                    else:
                        seen[pid] = {**row, "_match_kw": {kw}, "_match_n": 1}
            except Exception as e:
                # 单个关键词失败不影响整体
                print(f"[sem_search] kw={kw} error: {e}")

        # 3) 排序：命中数 desc, like_count desc
        ranked = sorted(seen.values(), key=lambda x: (x["_match_n"], x.get("like_count", 0)), reverse=True)

        # 4) 构造返回
        results: List[SearchResult] = []
        for r in ranked[:top_k]:
            score = round(0.6 + 0.1 * r["_match_n"] + min(0.3, r.get("like_count", 0) / 200), 3)
            results.append(SearchResult(
                post_id=int(str(r["id"]).replace("-", "")[:8], 16) % (10 ** 8),  # 生成数字 id（契约是 int）
                title="",
                content=r.get("content", "")[:160],
                score=score,
                post_type=r.get("type", ""),
            ))

        # 真实 id 也保留在 raw 字段里，便于 orchestrator 取
        output = SearchOutput(
            results=results,
            scores=[r.score for r in results],
            expanded_query=",".join(keywords),
            total_count=len(ranked),
        )
        data = output.dict()
        # 把真实 id 和额外信息塞进 results[].metadata
        for i, r in enumerate(ranked[:top_k]):
            data["results"][i]["metadata"] = {
                "real_id": r.get("id"),
                "tags": r.get("tags") or [],
                "like_count": r.get("like_count", 0),
                "author_id": r.get("author_id"),
                "match_n": r["_match_n"],
                "matched_keywords": list(r["_match_kw"]),
            }
        data["mode"] = "supabase"
        return self._create_response(task_id, data, None, (time.time() - start) * 1000)

    def _expand(self, keywords: List[str]) -> List[str]:
        """简单同义词扩展（不依赖 LLM）"""
        syn = {
            "表白": ["暗恋", "喜欢", "心动"],
            "暗恋": ["表白", "喜欢"],
            "脱单": ["表白", "对象", "恋爱"],
            "搭子": ["一起", "约", "组队"],
            "约饭": ["美食", "吃饭", "食堂"],
            "美食": ["食堂", "好吃", "推荐"],
            "学习": ["考研", "自习", "搭子"],
            "考研": ["学习", "复习", "搭子"],
            "失物": ["招领", "找", "捡到"],
            "招领": ["失物", "丢"],
            "二手": ["出", "闲置", "卖"],
            "求助": ["求", "帮", "怎么办"],
            "树洞": ["心情", "难过", "孤独"],
        }
        out: List[str] = []
        seen = set()
        for k in keywords:
            for s in [k] + syn.get(k, []):
                if s and s not in seen:
                    seen.add(s)
                    out.append(s)
        return out[:8]
