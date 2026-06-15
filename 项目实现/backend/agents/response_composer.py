"""
回复组织 Worker
根据情感、意图、检索结果综合组织回复文本

设计原则：
1. 共情 → 场景衔接 → 推荐结果，三段式但有"过渡感"，不机械拼接
2. 每个 intent 都有 4-6 种句式变体，调用时随机抽，避免重复
3. 引入实体（如用户说的"搭子/考研/美食"）回声，呼应用户原话
4. 情感与意图对齐：lonely + recommend 时先用共情再给推荐；emotional_vent 时不强行推帖
"""
import random
from typing import List
from .chat_contracts import (
    SentimentResult, IntentResult, RecommendedPost, ChatResponsePayload
)


# ====== 共情模板：更具体、更"有温度"，避免"我听到你了"这种套话 ======
EMPATHY_TEMPLATES = {
    "lonely": [
        "一个人待着的时候，世界好像都安静下来了~想说点什么尽管说",
        "有点孤单是正常的，别硬撑~跟我聊聊也许会好受一点",
        "抱抱你。空落落的时候最需要有人陪着，我就在这儿",
        "嗯…被世界抛在一旁的感觉真的不好受。来，我们聊点别的分散一下注意力？",
    ],
    "anxious": [
        "听起来脑子里装了好多事啊。先深吸一口气，肩膀放松下来再说话~",
        "焦虑这种情绪最会骗人了，别信它。咱们一件一件理",
        "压力大了想逃？别急，先让自己暂停一下",
        "深呼吸三次，慢慢吐气。我陪你一起理一理",
    ],
    "sad": [
        "能感到你心里堵着点什么。说出来会好受一些的",
        "想哭就哭，没关系。憋着才更难受",
        "有时候难过不需要理由，允许自己现在不开心就好",
        "我陪着你，慢慢说",
    ],
    "angry": [
        "气头上容易说过头的话，先让自己停一下再决定要不要回应",
        "我懂，被气到了最烦的是找不到出口。先来吐槽两句也行",
        "把火发出来再说，别憋坏了",
        "走开十秒钟，再回来。也许就有不一样的想法了",
    ],
    "excited": [
        "哇！什么好事让你这么开心？说来听听~",
        "隔着屏幕都能感受到你的快乐！✨",
        "这种时刻一定要记下来！",
    ],
    "positive": [
        "看你心情不错，我也跟着亮堂起来~",
        "嗯嗯！保持！",
        "好状态就是最好的状态，继续保持哦",
    ],
    "neutral": [
        "在呢，你说~",
        "想聊点啥？",
        "我在听~",
    ],
}

# ====== 意图场景衔接：呼应用户关键词 + 给出具体动作指引 ======
def _echo_intent(intent: IntentResult) -> str:
    """回声意图中的实体，让回复"接得上点" """
    entities = intent.entities or {}
    scenes = entities.get("scenes") or []
    post_type = intent.post_type

    if intent.primary_intent.value == "seek_companion":
        if "考研" in scenes:
            return "考研路很长，找个靠谱搭子互相监督确实很重要"
        if "学习" in scenes or "自习" in scenes:
            return "学习这件事有个伴，效率真的翻倍"
        if "运动" in scenes or "跑步" in scenes or "约球" in scenes:
            return "运动搭子最怕半途而废，一起打卡才香"
        if "吃饭" in scenes or "美食" in scenes or "约饭" in scenes:
            return "饭搭子可是校园生活幸福感的关键~"
        return "找搭子这事我也是认真的，让我帮你筛选一下"

    if intent.primary_intent.value == "seek_advice":
        return "你愿意说具体情况吗？说越细我越能帮上忙"

    if intent.primary_intent.value == "emotional_vent":
        return "想说就说，这里只有我，没人会judge你"

    if intent.primary_intent.value == "search_post":
        if post_type == "confession":
            return "表白墙上的故事我都熟，让我帮你挖"
        if post_type == "share":
            return "让我翻翻今天大家分享了什么~"
        if post_type == "lost":
            return "失物招领的帖子我都标记着呢，说说具体情况？"
        return "墙上内容挺多，让我先帮你筛一筛"

    if intent.primary_intent.value == "recommend":
        return "不知道看什么的时候，就让我带你随便逛逛吧"

    if intent.primary_intent.value == "chitchat":
        return "瞎聊我最在行了~"

    if intent.primary_intent.value == "greeting":
        return "嗨！今天有什么想聊的？"

    return ""


# ====== 推荐结果衔接：按数量、意图、情感差异化 ======
RECOMMEND_INTROS = {
    "seek_companion": [
        "墙上正好有 {n} 个相关帖，找搭子看这里 👇",
        "帮你筛了 {n} 个靠谱的，瞅瞅有没有合眼缘的 👇",
        "{n} 条新鲜出炉，挑一个去搭讪吧 👇",
    ],
    "search_post": [
        "帮你找到 {n} 条相关帖 👇",
        "墙上 {n} 条内容和你说的有关 👇",
        "翻了翻，有 {n} 条挺对你胃口 👇",
    ],
    "recommend": [
        "挑了 {n} 条给你 👇 看看有没有戳中你的？",
        "给你选了 {n} 条轻松好读的 👇 随便翻翻",
        "{n} 条质量都还不错 👇",
    ],
    "emotional_vent": [
        "看几条治愈系的吧，也许会好受一点 👇",
        "墙上的故事有时比自己一个人扛着更安慰 👇",
    ],
}


# ====== 后续建议 ======
SUGGESTION_BANK = {
    "seek_companion": ["想找学习搭子", "约个饭搭子", "运动搭子", "看看表白帖"],
    "seek_advice": ["具体说说情况", "听听别人怎么做的", "墙上有类似经验"],
    "emotional_vent": ["继续说，我在听", "看看治愈帖", "墙上的故事"],
    "search_post": ["表白墙", "失物招领", "活动通知", "美食推荐"],
    "recommend": ["换一批看看", "推荐表白帖", "推荐学习帖", "随便聊聊"],
    "chitchat": ["今天心情如何", "学校最近有什么活动", "随便聊聊"],
    "greeting": ["今天有什么新鲜事", "想找点什么看看", "随便聊聊"],
}

EMOTION_EMOJI = {
    "positive": "😊", "neutral": "🙂", "lonely": "🤗",
    "anxious": "🌿", "sad": "💙", "excited": "✨", "angry": "🍃"
}


def _format_intro(intent: IntentResult, count: int) -> str:
    """根据意图 + 数量选一句推荐语"""
    intent_key = intent.primary_intent.value
    if intent_key not in RECOMMEND_INTROS:
        if intent_key == "seek_companion":
            intent_key = "seek_companion"
        else:
            intent_key = "recommend"
    template = random.choice(RECOMMEND_INTROS[intent_key])
    return template.format(n=count)


def _filler(sentiment: SentimentResult, intent: IntentResult) -> str:
    """根据情绪/意图组合，加一个过渡短句，让共情→意图衔接更自然"""
    label = sentiment.label.value
    intent_v = intent.primary_intent.value

    if label == "lonely" and intent_v in ("recommend", "search_post"):
        return "与其一个人发呆，不如看点别人在干嘛"
    if label == "anxious" and intent_v in ("recommend", "search_post"):
        return "看点轻松的内容，先把心放空"
    if label == "sad" and intent_v in ("recommend", "search_post"):
        return "看点温暖的东西，慢慢会好的"
    if label == "angry" and intent_v in ("recommend", "search_post"):
        return "看点别的转移一下注意力"
    if label == "excited":
        return "趁着这股劲，找点有意思的继续嗨"
    if intent_v == "emotional_vent" and sentiment.need_empathy:
        return "我没走，你慢慢说"
    return ""


class ResponseComposer:
    """回复组织器"""

    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    def compose(
        self,
        sentiment: SentimentResult,
        intent: IntentResult,
        recommended_posts: List[RecommendedPost],
    ) -> ChatResponsePayload:
        """组织回复"""
        parts: List[str] = []

        # 1) 情感共情 / 闲聊开场
        empathy_pool = EMPATHY_TEMPLATES.get(sentiment.label.value, EMPATHY_TEMPLATES["neutral"])
        parts.append(random.choice(empathy_pool))

        # 2) 意图回声 + 场景衔接
        echo = _echo_intent(intent)
        if echo:
            parts.append(echo)

        # 3) 情绪→推荐过渡短句（让共情到推荐不突兀）
        filler = _filler(sentiment, intent)
        if filler and recommended_posts:
            parts.append(filler)

        # 4) 检索/推荐结果
        if recommended_posts:
            count = len(recommended_posts)
            parts.append(_format_intro(intent, count))

        # 5) 情感宣泄时不强推帖，但给建议
        text = "\n\n".join([p for p in parts if p])

        # 6) 后续建议（避免和上轮重复）
        suggestions = SUGGESTION_BANK.get(intent.primary_intent.value, SUGGESTION_BANK["chitchat"])[:3]

        return ChatResponsePayload(
            text=text,
            emotion_emoji=EMOTION_EMOJI.get(sentiment.label.value, "😊"),
            suggestions=suggestions,
            recommended_posts=recommended_posts,
        )
