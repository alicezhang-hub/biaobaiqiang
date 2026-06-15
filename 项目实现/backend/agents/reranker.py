"""
重排序 Worker
对搜索结果按相关度+时间+个性化加权
"""
from typing import List, Dict, Any
from datetime import datetime


class Reranker:
    """重排序器"""

    @staticmethod
    def rerank(items: List[Dict[str, Any]], original_query: str, user_id: str = None) -> List[Dict[str, Any]]:
        """
        评分公式:
          score = 0.6 * relevance + 0.25 * freshness + 0.15 * popularity
        """
        if not items:
            return items

        now = datetime.now()
        scored = []
        for it in items:
            # 相关度：默认0.5，含query则+0.5
            content = (it.get("content") or "") + " " + " ".join(it.get("tags") or [])
            relevance = 0.4
            if original_query and original_query in content:
                relevance += 0.4
            for tag in (it.get("tags") or []):
                if original_query and original_query in tag:
                    relevance += 0.1
            relevance = min(1.0, relevance)

            # 新鲜度
            created_at = it.get("created_at")
            freshness = 0.5
            if created_at:
                try:
                    if isinstance(created_at, str):
                        # 取前 10 个字符当日期
                        date_str = created_at[:10]
                        d = datetime.strptime(date_str, "%Y-%m-%d")
                        days = (now - d).days
                        if days <= 1: freshness = 1.0
                        elif days <= 7: freshness = 0.8
                        elif days <= 30: freshness = 0.6
                        else: freshness = 0.3
                except Exception:
                    freshness = 0.5

            # 热度
            like_count = it.get("like_count", 0) or 0
            popularity = min(1.0, like_count / 100.0)

            final = 0.6 * relevance + 0.25 * freshness + 0.15 * popularity
            it["_rerank_score"] = round(final, 3)
            scored.append(it)

        scored.sort(key=lambda x: x.get("_rerank_score", 0), reverse=True)
        return scored
