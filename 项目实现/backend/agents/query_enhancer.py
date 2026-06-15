"""
查询增强 Worker
对用户输入的关键词做：
1. 拼写纠错（简易）
2. 同义词扩展
3. 实体/场景识别
4. 查询改写
"""
import re
from typing import List
from pydantic import BaseModel


SYNONYM_MAP = {
    "表白": ["告白", "暗恋", "喜欢", "喜欢一个人", "心意"],
    "搭子": ["约饭", "学习", "运动", "跑步", "考研", "自习"],
    "表白墙": ["表白", "告白", "暗恋", "喜欢"],
    "告白": ["表白", "暗恋", "喜欢"],
    "考研": ["学习", "复习", "自习", "搭子", "考试"],
    "美食": ["食堂", "好吃", "推荐", "餐厅", "麻辣烫"],
    "运动": ["跑步", "健身", "打球", "夜跑", "约球"],
    "失物": ["招领", "丢", "找", "捡到"],
    "招领": ["失物", "丢", "找"],
    "活动": ["比赛", "比赛通知", "讲座", "聚会"],
    "孤独": ["寂寞", "一个人", "无聊", "没意思"],
    "学习": ["考研", "自习", "搭子", "复习", "作业", "考试"],
}


class EnhancedQuery(BaseModel):
    original: str
    expanded_keywords: List[str]
    related_tags: List[str]
    post_type_hint: str = None
    rewrite: str


class QueryEnhancer:
    """查询增强器"""

    def enhance(self, text: str) -> EnhancedQuery:
        text_clean = text.strip()
        expansions: List[str] = []
        tags: List[str] = []
        seen = set()
        post_type = None

        # 同义词扩展
        for word, syns in SYNONYM_MAP.items():
            if word in text_clean:
                if word not in seen:
                    expansions.append(word)
                    seen.add(word)
                for s in syns:
                    if s not in seen:
                        expansions.append(s)
                        seen.add(s)
                tags.append(word)

        # 场景 → 帖子类型
        SCENE_TO_TYPE = {
            "表白": "confession", "告白": "confession", "暗恋": "confession",
            "美食": "share", "食堂": "share", "学习": "share",
            "运动": "activity", "跑步": "activity", "活动": "activity",
            "失物": "lost", "招领": "lost",
            "吐槽": "rant",
        }
        for scene, ptype in SCENE_TO_TYPE.items():
            if scene in text_clean and post_type is None:
                post_type = ptype

        # 改写
        if expansions:
            rewrite = " OR ".join(expansions[:6])
        else:
            rewrite = text_clean

        return EnhancedQuery(
            original=text_clean,
            expanded_keywords=expansions or [text_clean],
            related_tags=list(set(tags)),
            post_type_hint=post_type,
            rewrite=rewrite
        )
