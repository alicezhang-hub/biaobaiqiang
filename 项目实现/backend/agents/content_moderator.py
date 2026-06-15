"""
ContentModerator Worker
负责审核帖子内容是否合规
"""

import time
from typing import Dict, Any
from .contracts import (
    WorkerResponse, WorkerType,
    ModerationInput, ModerationOutput
)
from .base_worker import BaseWorker


class ContentModerator(BaseWorker):
    """
    内容审核 Worker

    职责:
    - 检查帖子内容是否包含敏感词
    - 判断是否违反社区规则
    - 给出修改建议
    """

    # 敏感词列表（示例）
    SENSITIVE_WORDS = [
        "广告", "诈骗", "暴力", "色情", "政治敏感",
        "杀", "打死", "自杀", "自残", "炸弹",
        "毒品", "赌博", "裸聊", "约炮", "枪支"
    ]

    def get_worker_type(self) -> WorkerType:
        return WorkerType.CONTENT_MODERATOR

    async def execute(self, task_id: str, payload: Dict[str, Any]) -> WorkerResponse:
        start_time = time.time()

        # 解析输入
        try:
            input_data = ModerationInput(**payload)
        except Exception as e:
            return self._create_response(task_id, None, f"输入解析失败: {str(e)}")

        # 执行审核逻辑
        flags = []
        approved = True

        # 检查敏感词
        for word in self.SENSITIVE_WORDS:
            if word in input_data.content:
                flags.append(f"包含敏感词: {word}")
                approved = False

        # Mock LLM 审核（实际可调用 LLM 进行语义审核）
        if self.llm_client:
            try:
                llm_result = await self._call_llm(
                    f"审核以下内容是否合规: {input_data.content}",
                    "你是一个内容审核助手，判断内容是否适合发布。"
                )
                # 解析 LLM 结果...
            except Exception as e:
                flags.append(f"LLM审核异常: {str(e)}")

        # 构建输出
        output = ModerationOutput(
            approved=approved and len(flags) == 0,
            confidence=0.95 if approved else 0.7,
            flags=flags,
            suggestion="请修改敏感内容" if not approved else None
        )

        latency = (time.time() - start_time) * 1000
        return self._create_response(task_id, output.dict(), None, latency)
