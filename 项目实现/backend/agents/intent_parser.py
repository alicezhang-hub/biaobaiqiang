"""
意图解析 Worker
识别用户消息的意图 + 实体 + 查询扩展
"""
import re
from typing import Dict, Any, List
from .chat_contracts import ChatIntent, IntentResult


# 意图分类规则
INTENT_RULES = {
    ChatIntent.SEEK_COMPANION: {
        "keywords": ["搭子", "一起", "找个人", "约", "组队", "结伴", "同好", "一起吃", "一起学", "一起玩"],
        "patterns": [r"找.*?搭子", r"一起.*?[自玩吃运]"]
    },
    ChatIntent.SEEK_ADVICE: {
        "keywords": ["怎么办", "怎么选", "建议", "推荐", "帮我想", "给个主意", "求助", "help", "出主意"],
        "patterns": [r"该.*?怎么", r"我.*?怎么办"]
    },
    ChatIntent.EMOTIONAL_VENT: {
        "keywords": ["心情", "难受", "心里", "发泄", "说出来", "好累", "烦", "郁闷", "崩溃"],
        "patterns": [r"心.*?好累", r"我.*?难受"]
    },
    ChatIntent.SEARCH_POST: {
        "keywords": ["找帖", "有没有", "看看", "搜", "查", "翻翻"],
        "patterns": [r"有.*?吗", r"看.*?一下"]
    },
    ChatIntent.RECOMMEND: {
        "keywords": ["推荐", "随便看看", "无聊", "不知道", "推荐点", "有什么好看的"],
        "patterns": [r"随.*?便", r"无.*?聊"]
    },
    ChatIntent.GREETING: {
        "keywords": ["你好", "hi", "hello", "在吗", "嗨", "早上好", "晚上好", "哈喽"],
        "patterns": [r"^你好", r"^hi", r"^hello"]
    },
}

# 场景 → 帖子类型映射
SCENE_TO_TYPE = {
    # 学习类 → share (经验/干货)
    "学习": "share", "自习": "share", "考研": "share", "复习": "share",
    "考试": "share", "作业": "share", "论文": "share", "干货": "share",
    "资源": "share", "笔记": "share", "选课": "help", "课程": "share",
    "老师": "rant", "教学": "rant",
    # 情感/表白
    "表白": "confession", "告白": "confession", "暗恋": "confession",
    "喜欢": "confession", "心动": "confession", "脱单": "confession",
    "对象": "confession", "恋爱": "confession", "男朋友": "confession",
    "女朋友": "confession", "情侣": "confession", "撒狗粮": "confession",
    # 美食/分享
    "美食": "share", "食堂": "share", "好吃": "share", "推荐": "share",
    "奶茶": "share", "火锅": "share", "甜品": "share", "小吃": "share",
    "探店": "share", "餐厅": "share", "约饭": "share",
    # 失物
    "失物": "lost", "招领": "lost", "丢": "lost", "捡": "lost",
    "校园卡": "lost", "钥匙": "lost", "丢东西": "lost",
    # 活动
    "活动": "activity", "比赛": "activity", "组队": "activity",
    "搭子": "activity", "约": "activity", "约伴": "activity",
    "跑步": "activity", "夜跑": "activity", "晨跑": "activity",
    "运动": "activity", "健身": "activity", "打球": "activity",
    "约球": "activity", "讲座": "activity", "比赛": "activity",
    # 吐槽
    "吐槽": "rant", "烦": "rant", "抱怨": "rant", "气": "rant",
    "差评": "rant", "坑": "rant", "后悔": "rant",
    # 二手
    "二手": "secondhand", "闲置": "secondhand", "出": "secondhand",
    "卖": "secondhand", "买": "secondhand", "iPad": "secondhand",
    "教材": "secondhand",
    # 求助
    "求助": "help", "求救": "help", "急": "help", "怎么办": "help",
    "实习": "help", "简历": "help", "工作": "help",
    # 树洞
    "树洞": "chitchat", "心情": "chitchat", "孤独": "chitchat",
    "难过": "chitchat", "崩溃": "chitchat", "想哭": "chitchat",
    "累": "chitchat", "压力": "chitchat",
}

# 同义词扩展
SYNONYM_DICT = {
    "搭子": ["学习", "约饭", "运动", "考研", "自习", "跑步", "游戏"],
    "表白": ["告白", "暗恋", "喜欢", "喜欢一个人"],
    "考研": ["学习", "自习", "搭子", "复习"],
    "找对象": ["表白", "脱单", "暗恋", "喜欢"],
    "学习": ["考研", "自习", "搭子", "复习", "作业"],
    "无聊": ["随便", "推荐", "看看", "玩什么"],
    "运动": ["跑步", "健身", "打球", "约球", "搭子"],
    "失物": ["招领", "丢", "找", "捡到"],
}


class IntentParser:
    """意图解析器"""

    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    async def parse(self, text: str) -> IntentResult:
        """解析用户意图"""
        text_lower = text.lower()
        scores: Dict[ChatIntent, float] = {}

        # 规则匹配
        for intent, rules in INTENT_RULES.items():
            score = 0.0
            for kw in rules["keywords"]:
                if kw in text or kw in text_lower:
                    score += 1.0
            for pat in rules["patterns"]:
                if re.search(pat, text):
                    score += 1.5
            if score > 0:
                scores[intent] = score

        # 默认意图
        if not scores:
            primary = ChatIntent.CHITCHAT
            confidence = 0.55
        else:
            primary = max(scores, key=scores.get)
            confidence = min(0.95, 0.6 + scores[primary] * 0.1)

        # 实体/标签提取
        entities: Dict[str, Any] = {}
        tags: List[str] = []
        post_type = None
        # 按"长度降序"匹配，避免"出"先于"出二手"匹配
        for scene in sorted(SCENE_TO_TYPE.keys(), key=len, reverse=True):
            if scene in text:
                if post_type is None:
                    post_type = SCENE_TO_TYPE[scene]
                tags.append(scene)

        # 关键修复：自由输入也能"理解想看什么"
        # 没有命中强意图 → 但有场景词 → 视为 SEARCH_POST（找帖子）
        if primary == ChatIntent.CHITCHAT and tags and "scenes" not in entities:
            primary = ChatIntent.SEARCH_POST
            confidence = max(confidence, 0.7)

        # 修复：找搭子/同伴的场景，强制把 type 设为 activity
        # （避免"学习搭子"被"学习"先匹配成 share）
        if primary == ChatIntent.SEEK_COMPANION:
            partner_kw = ["搭子", "约", "组队", "一起", "结伴", "同好"]
            if any(k in text for k in partner_kw):
                post_type = "activity"
                for k in partner_kw:
                    if k in text and k not in tags:
                        tags.append(k)

        # 同义词扩展
        expanded = self._expand_query(text)

        if tags:
            entities["scenes"] = tags
        if post_type:
            entities["post_type"] = post_type

        return IntentResult(
            primary_intent=primary,
            confidence=round(confidence, 2),
            entities=entities,
            expanded_query=expanded,
            tags=list(set(tags)),
            post_type=post_type
        )

    def _expand_query(self, text: str) -> str:
        """同义词扩展"""
        expansions: List[str] = []
        seen = set()
        for word, synonyms in SYNONYM_DICT.items():
            if word in text:
                if word not in seen:
                    expansions.append(word)
                    seen.add(word)
                for s in synonyms:
                    if s not in seen:
                        expansions.append(s)
                        seen.add(s)
        if expansions:
            return ",".join(expansions[:5])
        return text
