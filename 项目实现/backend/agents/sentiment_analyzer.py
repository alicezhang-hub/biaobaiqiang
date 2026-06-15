"""
情感识别 Worker
分析用户消息的情感倾向，识别是否需要共情回应
"""
import re
from typing import List
from .chat_contracts import SentimentLabel, SentimentResult


# 情感词典（基于规则，可替换为 LLM）
EMOTION_LEXICON = {
    SentimentLabel.LONELY: {
        "keywords": ["孤独", "寂寞", "一个人", "没人陪", "无聊", "没人玩", "没意思", "没朋友", "孤零零", "落单"],
        "patterns": [r"好.*?孤单", r"没人.*?陪", r"想.*?陪伴"]
    },
    SentimentLabel.ANXIOUS: {
        "keywords": ["焦虑", "压力", "紧张", "担心", "害怕", "不安", "崩溃", "内耗", "心慌", "喘不过气"],
        "patterns": [r"压力.*?大", r"很.*?焦虑", r"快.*?崩溃"]
    },
    SentimentLabel.SAD: {
        "keywords": ["难过", "伤心", "哭", "失望", "沮丧", "失落", "心疼", "委屈", "心痛", "郁闷", "不开心", "难受", "失恋", "分手", "离别", "想哭", "崩溃了", "emo", "心碎"],
        "patterns": [r"好.*?难过", r"想.*?哭", r"很.*?伤心", r"失.*?恋", r"分.*?手"]
    },
    SentimentLabel.ANGRY: {
        "keywords": ["生气", "愤怒", "气死", "讨厌", "烦死", "烦人", "气炸", "愤怒", "火大"],
        "patterns": [r"气.*?死", r"太.*?烦"]
    },
    SentimentLabel.EXCITED: {
        "keywords": ["开心", "高兴", "兴奋", "快乐", "爽", "太棒", "激动", "喜悦", "惊喜", "happy"],
        "patterns": [r"太.*?开心", r"好.*?兴奋"]
    },
    SentimentLabel.POSITIVE: {
        "keywords": ["好", "不错", "满意", "喜欢", "期待", "感谢", "谢谢", "赞", "推荐", "谢谢"],
        "patterns": [r"很.*?好", r"不.*?错"]
    },
}


class SentimentAnalyzer:
    """情感分析器"""

    def __init__(self, llm_client=None):
        self.llm_client = llm_client  # 预留 LLM 接入

    async def analyze(self, text: str) -> SentimentResult:
        """分析文本情感"""
        text_lower = text.lower()
        matched_keywords: List[str] = []
        scores: dict = {}

        # 规则匹配
        for label, rules in EMOTION_LEXICON.items():
            label_score = 0.0
            for kw in rules["keywords"]:
                if kw in text or kw in text_lower:
                    label_score += 1.0
                    matched_keywords.append(kw)
            for pattern in rules["patterns"]:
                if re.search(pattern, text):
                    label_score += 1.5
            if label_score > 0:
                scores[label] = label_score

        # 弱化正面/中性，避免过度匹配
        if SentimentLabel.POSITIVE in scores and max(
            (s for k, s in scores.items() if k != SentimentLabel.POSITIVE), default=0
        ) > 0:
            del scores[SentimentLabel.POSITIVE]

        if not scores:
            return SentimentResult(
                label=SentimentLabel.NEUTRAL,
                score=0.6,
                keywords=[],
                need_empathy=False
            )

        # 取最高分
        best_label = max(scores, key=scores.get)
        raw_score = scores[best_label]
        confidence = min(0.95, 0.55 + raw_score * 0.1)

        # 负向情感需要共情
        need_empathy = best_label in {
            SentimentLabel.LONELY,
            SentimentLabel.ANXIOUS,
            SentimentLabel.SAD,
            SentimentLabel.ANGRY,
        }

        return SentimentResult(
            label=best_label,
            score=round(confidence, 2),
            keywords=list(set(matched_keywords)),
            need_empathy=need_empathy
        )
