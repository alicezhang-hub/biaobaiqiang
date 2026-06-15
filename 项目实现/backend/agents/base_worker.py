"""
Worker 基类定义
所有 Worker 继承此基类，实现统一的接口
"""

import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from .contracts import WorkerResponse, WorkerType


class BaseWorker(ABC):
    """
    Worker 基类

    所有 Worker 必须实现:
    - execute(): 执行具体任务
    - get_worker_type(): 返回 Worker 类型标识
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self._name = self.__class__.__name__

    @abstractmethod
    async def execute(self, task_id: str, payload: Dict[str, Any]) -> WorkerResponse:
        """执行任务，返回结果"""
        pass

    @abstractmethod
    def get_worker_type(self) -> WorkerType:
        """返回 Worker 类型"""
        pass

    def _create_response(
        self,
        task_id: str,
        output: Optional[Dict[str, Any]],
        error: Optional[str] = None,
        latency_ms: float = 0.0
    ) -> WorkerResponse:
        """创建标准响应"""
        return WorkerResponse(
            success=error is None,
            task_id=task_id,
            worker_type=self.get_worker_type(),
            output=output,
            error=error,
            latency_ms=latency_ms
        )

    async def _call_llm(self, prompt: str, system_prompt: str = None) -> str:
        """调用 LLM（如果配置）"""
        if self.llm_client:
            return await self.llm_client.chat(prompt, system_prompt)
        return "MOCK_LLM_RESPONSE"
