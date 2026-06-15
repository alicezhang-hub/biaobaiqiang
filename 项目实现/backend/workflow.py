"""
AI工作流引擎
包含 H(理解) → I(生成) → J(优化) 串链

支持三种模式：
1. SmartSearch (默认): 超快本地语义引擎 (<50ms)
2. Mock: 增强版关键词匹配
3. LLM: 真实AI API调用 (1-3s)
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime


class AIWorkflow:
    """AI工作流引擎 - 智能模式切换"""

    def __init__(self, llm_client=None, mode: str = "smart"):
        """
        初始化工作流引擎

        Args:
            llm_client: LLM 客户端实例（可选）
            mode: 运行模式
                - "smart": 智能混合模式（推荐，最快最准）
                - "mock": 增强版Mock（快速）
                - "llm": 真实LLM API（慢但智能）
        """
        self.llm_client = llm_client
        self.mode = mode
        self.execution_log = []
        self.smart_engine = None

        if mode == "smart":
            try:
                from smart_search import SmartSearchEngine
                self.smart_engine = SmartSearchEngine(use_llm=False)
                print("[INFO] Using SMART search engine (ultra-fast)")
            except Exception as e:
                print(f"[WARN] Smart engine failed: {e}, fallback to mock")
                self.mode = "mock"

        elif mode == "llm":
            if self.llm_client is None:
                try:
                    from llm_client import get_llm_client
                    self.llm_client = get_llm_client()
                    print("[INFO] Initialized real LLM client")
                except Exception as e:
                    print(f"[WARN] LLM init failed: {e}, fallback to mock")
                    self.mode = "mock"
            else:
                print("[INFO] Using REAL LLM API")

    def _log(self, node: str, step: str, input_data: Any, output_data: Any):
        """记录执行日志"""
        log_entry = {
            "node": node,
            "step": step,
            "timestamp": datetime.now().isoformat(),
            "input": input_data,
            "output": output_data
        }
        self.execution_log.append(log_entry)
        print(f"\n[{node}] {step}")
        print(f"  输入: {str(input_data)[:200]}...")
        print(f"  输出: {str(output_data)[:200]}...")

    async def execute(self, user_query: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        执行完整工作流: H → I → J
        """
        self.execution_log = []
        context = context or {}

        # H节点: 理解意图
        intent = await self._h_understand_intent(user_query)
        self._log("H", "理解意图", user_query, intent)

        # I节点: 生成代码
        code = await self._i_generate_code(intent, context)
        self._log("I", "生成代码", intent, code)

        # J节点: 优化代码
        optimized = await self._j_optimize_code(code, intent, context)
        self._log("J", "优化代码", code, optimized)

        return {
            "intent": intent,
            "code": code,
            "optimized": optimized,
            "log": self.execution_log
        }

    async def _h_understand_intent(self, query: str) -> Dict[str, Any]:
        """
        H节点: 理解用户意图
        输入: 用户原始Query
        输出: 结构化Intent对象

        模式优先级：smart > llm > mock
        """
        if self.mode == "smart" and self.smart_engine:
            try:
                intent = await self.smart_engine.understand_intent(query)
                return {
                    "intent_type": "query_post",
                    "entities": {
                        "keywords": intent.keywords,
                        "synonyms": intent.synonyms,
                        "all_search_terms": intent.keywords + intent.synonyms,
                        "type": intent.post_type,
                        "filters": {"status": 1},
                        "is_anonymous": False,
                        "matched_topics": intent.semantic_groups,
                        "_engine": "smart"
                    },
                    "action": intent.action,
                    "confidence": intent.confidence
                }
            except Exception as e:
                print(f"[WARN] Smart engine failed: {e}, fallback to mock")

        if self.mode == "llm" and self.llm_client:
            try:
                return await self._real_understand_intent(query)
            except Exception as e:
                print(f"[WARN] LLM failed: {e}, fallback to mock")

        return self._mock_understand_intent(query)

    async def _real_understand_intent(self, query: str) -> Dict[str, Any]:
        """使用真实 LLM 理解意图"""
        system_prompt = """你是一个校园社交平台的智能意图识别系统。
你的任务是分析用户的自然语言查询，提取关键信息并返回结构化的意图数据。

分析规则：
1. **意图类型判断**：
   - query_post: 用户想搜索、查找、推荐内容（"找"、"搜"、"推荐"、"有没有"、"想看"等）
   - create_post: 用户想发布内容（"发布"、"发帖"、"分享"、"求助"、"问问"等）
   - interactive: 用户想互动（"点赞"、"喜欢"、"支持"、"评论"等）
   - chat: 用户想联系他人（"私信"、"加好友"、"认识"、"交友"等）

2. **关键词提取**：
   - 提取核心实体词（学习、运动、美食、社交、活动等主题词）
   - 提取具体需求词（搭子、伙伴、队友、对象等关系词）
   - 提取修饰词（好的、便宜的、附近的等形容词）
   - 最多保留5个最相关的关键词

3. **帖子类型推断**：
   - confession: 表白、恋爱、暗恋、脱单相关
   - activity: 活动、组队、搭子、运动、学习小组
   - share: 美食、推荐、分享、二手、经验
   - rant: 吐槽、抱怨、问题、建议
   - lost_found: 失物招领、丢失、捡到

4. **置信度计算**：
   - 明确的查询意图：0.9-1.0
   - 模糊但有方向：0.7-0.9
   - 非常模糊：0.5-0.7"""

        prompt = f"""请分析以下用户查询：

用户输入："{query}"

要求：
1. 识别用户的核心意图
2. 提取所有关键词（包括隐含语义）
3. 推断最可能的帖子类型
4. 给出置信度评分"""

        try:
            result = await self.llm_client.structured_output(
                prompt=prompt,
                output_format={
                    "intent_type": "query_post",
                    "entities": {
                        "keywords": ["学习", "搭子"],
                        "type": "activity",
                        "filters": {},
                        "is_anonymous": False,
                        "matched_topics": ["学习", "社交"]
                    },
                    "action": "search",
                    "confidence": 0.95
                },
                system_prompt=system_prompt
            )

            # 验证和清理结果
            if not isinstance(result.get("entities"), dict):
                result["entities"] = {}

            if not result["entities"].get("keywords"):
                result["entities"]["keywords"] = []

            if not result["entities"].get("type"):
                result["entities"]["type"] = "share"

            result.setdefault("confidence", 0.8)
            result.setdefault("action", "search")

            print(f"[LLM] 意图理解成功: {result['intent_type']} | 关键词: {result['entities'].get('keywords', [])}")

            return result

        except Exception as e:
            raise RuntimeError(f"LLM 结构化输出解析失败: {e}")

    def _mock_understand_intent(self, query: str) -> Dict[str, Any]:
        """模拟理解意图（无LLM时使用）- 增强版"""
        keywords = []
        intent_type = "query_post"
        action = "search"
        query_lower = query.lower().strip()

        # 扩展的意图识别词库
        search_words = ["推荐", "想要", "找", "有没有", "搜索", "查一下", "想找", "求",
                       "看看", "找找", "帮我找", "想知道", "有谁", "有人", "哪些",
                       "什么", "哪里", "怎么", "如何", "哪个"]
        create_words = ["发布", "发帖", "说说", "分享", "我想", "我要", "想发",
                       "求助", "问问", "咨询"]
        like_words = ["点赞", "喜欢", "支持", "棒", "厉害", "太好了"]
        chat_words = ["私信", "发消息", "认识", "联系", "加好友", "交朋友"]

        # 识别动作类型
        if any(word in query for word in create_words):
            intent_type = "create_post"
            action = "create"
            keywords = []
        elif any(word in query for word in like_words):
            intent_type = "interactive"
            action = "like"
            keywords = []
        elif any(word in query for word in chat_words):
            intent_type = "chat"
            action = "send_message"
            keywords = []
        else:
            intent_type = "query_post"
            action = "search"

        if action == "search":
            # 增强的主题词映射（包含同义词和相关词）
            topic_patterns = {
                "学习": {
                    "keywords": ["学习", "自习", "图书馆", "复习", "考试", "作业", "课程",
                               "考研", "笔记", "高数", "英语", "编程", "代码", "项目",
                               "论文", "实验", "上课", "老师", "学霸", "搭子"],
                    "type": "activity",
                    "weight": 1.0
                },
                "运动": {
                    "keywords": ["运动", "跑步", "健身", "篮球", "足球", "羽毛球", "网球",
                               "游泳", "夜跑", "晨跑", "健身房", "操场", "体育", "锻炼",
                               "瑜伽", "骑行", "滑板", "乒乓球"],
                    "type": "activity",
                    "weight": 0.9
                },
                "美食": {
                    "keywords": ["美食", "食堂", "吃饭", "餐厅", "好吃", "推荐菜", "小吃",
                               "外卖", "奶茶", "火锅", "烧烤", "麻辣烫", "甜品", "咖啡",
                               "零食", "聚餐", "约饭", "探店"],
                    "type": "share",
                    "weight": 0.95
                },
                "娱乐": {
                    "keywords": ["电影", "游戏", "KTV", "唱歌", "聚会", "活动", "音乐",
                               "演唱会", "剧本杀", "桌游", "动漫", "追剧", "综艺",
                               "周末", "放假", "旅游", "拍照"],
                    "type": "activity",
                    "weight": 0.85
                },
                "生活": {
                    "keywords": ["兼职", "实习", "租房", "二手", "失物", "招领", "丢",
                               "捡到", "帮忙", "求助", "建议", "吐槽", "抱怨", "问题",
                               "快递", "打印", "考证", "四六级", "驾照"],
                    "type": "share" if any(w in query for w in ["二手", "失物", "招领"]) else "rant",
                    "weight": 0.8
                },
                "社交": {
                    "keywords": ["朋友", "聊天", "认识", "交友", "约会", "恋爱", "表白",
                               "喜欢", "心动", "暗恋", "脱单", "对象", "男/女朋友",
                               "搭子", "伙伴", "队友", "组队"],
                    "type": "confession",
                    "weight": 1.0
                }
            }

            # 计算每个主题的匹配得分
            topic_scores = {}
            for topic, config in topic_patterns.items():
                score = 0
                matched_words = []
                for keyword in config["keywords"]:
                    if keyword in query:
                        score += len(keyword) * config["weight"]
                        matched_words.append(keyword)

                if score > 0:
                    topic_scores[topic] = {
                        "score": score,
                        "matched_words": matched_words,
                        "type": config["type"]
                    }

            # 按得分排序主题
            sorted_topics = sorted(topic_scores.items(), key=lambda x: x[1]["score"], reverse=True)

            # 提取关键词
            if sorted_topics:
                for topic, data in sorted_topics[:2]:  # 取前2个最匹配的主题
                    keywords.extend(data["matched_words"])

                # 确定帖子类型（使用最高分主题的类型）
                best_topic = sorted_topics[0][0]
                post_type = topic_scores[best_topic]["type"]

                matched_topics = [t[0] for t in sorted_topics[:3]]
            else:
                post_type = "share"
                matched_topics = []

            # 如果没有匹配到预定义词，使用智能分词策略
            if not keywords:
                keywords = self._smart_tokenize(query)

            # 去重并限制数量
            keywords = list(dict.fromkeys(keywords))[:5]

            # 特殊处理常见查询模式
            if "搭子" in query or "伙伴" in query or "队友" in query:
                keywords.extend(["搭子", "伙伴"])
                post_type = "activity"

            if "表白" in query or "喜欢" in query or "心动" in query:
                post_type = "confession"

            return {
                "intent_type": intent_type,
                "entities": {
                    "keywords": keywords,
                    "type": post_type,
                    "filters": {"status": 1},
                    "is_anonymous": False,
                    "matched_topics": matched_topics,
                    "topic_scores": {k: v["score"] for k, v in topic_scores.items()}
                },
                "action": action,
                "confidence": min(0.95, 0.7 + len(keywords) * 0.05)
            }

        return {
            "intent_type": intent_type,
            "entities": {
                "keywords": keywords or [],
                "type": "share",
                "filters": {"status": 1},
                "is_anonymous": False
            },
            "action": action,
            "confidence": 0.9
        }

    def _smart_tokenize(self, text: str) -> List[str]:
        """智能分词 - 改进版"""
        import re

        stop_words = {
            "的", "了", "吗", "呢", "吧", "啊", "呀", "嘛", "哦", "哈", "嘛",
            "有", "没", "不", "很", "太", "最", "好", "想", "要", "找",
            "推", "荐", "一", "个", "些", "谁", "可以", "能不能", "有没有",
            "什么", "怎么", "如何", "这", "那", "它", "她", "他", "我", "你",
            "们", "在", "是", "把", "被", "让", "给", "向", "往", "从", "到",
            "和", "跟", "与", "或", "但", "而", "也", "都", "会", "能", "可",
            "要", "就", "还", "又", "再", "很", "真", "挺", "比较", "稍微"
        }

        # 预处理：移除标点符号和特殊字符
        text = re.sub(r'[，。、！？；：""''（）【】《》—…·～\s]+', ' ', text)

        # 分词
        tokens = text.split()

        # 过滤和筛选
        valid_tokens = []
        for token in tokens:
            token = token.strip()
            if len(token) >= 2 and token not in stop_words:
                valid_tokens.append(token)

        # 如果没有有效token，返回原始查询的主要部分
        if not valid_tokens:
            return [text[:10]] if len(text) > 2 else [text]

        return valid_tokens[:3]

    async def _i_generate_code(self, intent: Dict, context: Dict) -> Dict[str, Any]:
        """
        I节点: 生成代码
        输入: 结构化Intent
        输出: 可执行代码片段

        模式优先级：llm > mock
        """
        if self.mode == "llm" and self.llm_client:
            try:
                return await self._real_generate_code(intent)
            except Exception as e:
                print(f"[WARN] LLM 生成代码失败: {e}")
                print("[WARN] 降级使用 Mock 模式")
                keywords = intent.get("entities", {}).get("keywords", [])
                return self._mock_generate_code(intent, keywords)
        else:
            keywords = intent.get("entities", {}).get("keywords", [])
            return self._mock_generate_code(intent, keywords)

    async def _real_generate_code(self, intent: Dict) -> Dict[str, Any]:
        """使用真实 LLM 生成查询代码"""
        system_prompt = """你是一个数据库查询代码生成器。
根据用户的意图信息，生成最优的查询策略。

生成规则：
1. 根据关键词构建搜索条件
2. 支持多关键词组合查询（OR 条件）
3. 考虑帖子类型过滤
4. 按相关性和时间排序
5. 限制返回数量防止性能问题"""

        prompt = f"""请根据以下意图信息生成查询方案：

意图类型：{intent.get('intent_type')}
动作：{intent.get('action')}
关键词：{intent.get('entities', {}).get('keywords', [])}
帖子类型：{intent.get('entities', {}).get('type')}

要求：
1. 设计合理的查询参数
2. 预估返回结果数量
3. 说明查询优化建议"""

        try:
            result = await self.llm_client.structured_output(
                prompt=prompt,
                output_format={
                    "code_snippet": "SELECT * FROM posts WHERE ...",
                    "language": "sql",
                    "tool_calls": [
                        {
                            "tool": "database_query",
                            "params": {
                                "table": "posts",
                                "conditions": {"content_like": "关键词"},
                                "order_by": {"field": "created_at", "direction": "DESC"},
                                "limit": 20
                            }
                        }
                    ],
                    "estimated_rows": 10,
                    "optimization_tips": ["提示1", "提示2"]
                },
                system_prompt=system_prompt
            )

            # 确保必要字段存在
            result.setdefault("code_snippet", "")
            result.setdefault("language", "sql")
            result.setdefault("tool_calls", [])
            result.setdefault("estimated_rows", 5)

            print(f"[LLM] 代码生成成功: 预估 {result['estimated_rows']} 行")

            return result

        except Exception as e:
            raise RuntimeError(f"LLM 代码生成失败: {e}")

    def _mock_generate_code(self, intent: Dict, keywords: List[str]) -> Dict[str, Any]:
        """模拟生成代码（无LLM时使用）"""
        keyword = keywords[0] if keywords else "测试"

        if intent.get("action") == "search":
            sql = f"SELECT * FROM posts WHERE content LIKE '%{keyword}%' AND status = 1 ORDER BY created_at DESC LIMIT 20"
        elif intent.get("action") == "create":
            sql = "INSERT INTO posts ..."
        else:
            sql = "SELECT 1"

        return {
            "code_snippet": sql,
            "language": "sql",
            "tool_calls": [{
                "tool": "database_query",
                "params": {
                    "table": "posts",
                    "where": {"content": f"%{keyword}%"}
                }
            }],
            "estimated_rows": 5
        }

    async def _j_optimize_code(self, code: Dict, intent: Dict, context: Dict) -> Dict[str, Any]:
        """
        J节点: 优化代码
        输入: 初步代码
        输出: 优化后的代码

        模式优先级：llm > mock
        """
        if self.mode == "llm" and self.llm_client:
            try:
                return await self._real_optimize_code(code)
            except Exception as e:
                print(f"[WARN] LLM 优化代码失败: {e}")
                print("[WARN] 降级使用 Mock 模式")
                return self._mock_optimize_code(code, intent)
        else:
            return self._mock_optimize_code(code, intent)

    async def _real_optimize_code(self, code: Dict) -> Dict[str, Any]:
        """使用真实 LLM 优化代码"""
        original_sql = code.get("code_snippet", "")

        system_prompt = """你是一个 SQL 查询优化专家。
你的任务是分析并优化数据库查询语句，提供性能改进建议。

优化规则：
1. 避免 SELECT *，只查询必要字段
2. 使用索引友好的查询条件
3. 添加合理的 LIMIT 防止全表扫描
4. 考虑使用全文搜索替代 LIKE
5. 添加适当的 ORDER BY 排序"""

        prompt = f"""请分析并优化以下 SQL 查询：

原始 SQL：{original_sql}

要求：
1. 指出潜在的性能问题
2. 提供优化后的 SQL
3. 给出具体的优化建议
4. 评估性能提升幅度"""

        try:
            result = await self.llm_client.structured_output(
                prompt=prompt,
                output_format={
                    "optimized_code": "SELECT id, content, ... FROM posts WHERE ...",
                    "optimizations": ["优化点1", "优化点2"],
                    "performance_tips": "性能建议",
                    "improvement_estimate": "提升20-30%"
                },
                system_prompt=system_prompt
            )

            # 确保必要字段存在
            result.setdefault("optimized_code", original_sql)
            result.setdefault("optimizations", [])
            result.setdefault("performance_tips", "")

            print(f"[LLM] 代码优化成功: {len(result['optimizations'])} 个优化点")

            return result

        except Exception as e:
            raise RuntimeError(f"LLM 代码优化失败: {e}")

    def _mock_optimize_code(self, code: Dict, intent: Dict) -> Dict[str, Any]:
        """模拟优化代码（无LLM时使用）"""
        original_sql = code.get("code_snippet", "")

        optimizations = []
        optimized_sql = original_sql

        if "SELECT *" in original_sql:
            optimizations.append("将SELECT *改为具体列，减少数据传输")
            optimized_sql = original_sql.replace("SELECT *", "SELECT id, content, type, like_count, created_at")

        if "LIKE" in original_sql and "全文搜索" not in str(optimizations):
            optimizations.append("可考虑使用全文索引提升查询性能")

        if "ORDER BY created_at DESC LIMIT" not in original_sql:
            optimizations.append("添加ORDER BY和LIMIT防止全表扫描")
            optimized_sql = original_sql.rstrip().rstrip(";") + " ORDER BY created_at DESC LIMIT 20;"

        return {
            "optimized_code": optimized_sql,
            "optimizations": optimizations,
            "performance_tips": "建议在posts表的content列上添加全文索引"
        }

    def get_log(self) -> List[Dict]:
        """获取执行日志"""
        return self.execution_log
