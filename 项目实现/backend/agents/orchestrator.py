"""
Orchestrator - 中央调度器
负责接收请求、拆分任务、分发Worker、汇总结果
ADR-006: Supervisor拓扑架构
"""

import time
import asyncio
import uuid
from typing import Dict, Any, List
from .contracts import (
    UserRequest, SubTask, OrchestratorResponse,
    TaskType, WorkerType, WorkerResponse
)
from .content_moderator import ContentModerator
from .semantic_searcher import SemanticSearcher
from .recommendation_engine import RecommendationEngine


class Orchestrator:
    """
    中央调度器

    职责:
    1. 接收用户请求，解析意图
    2. 拆分成子任务
    3. 分发给对应 Worker
    4. 汇总结果返回
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client

        # 注册 Workers
        self.workers = {
            WorkerType.CONTENT_MODERATOR: ContentModerator(llm_client),
            WorkerType.SEMANTIC_SEARCHER: SemanticSearcher(llm_client),
            WorkerType.RECOMMENDATION_ENGINE: RecommendationEngine(llm_client),
        }

    async def process(self, request: UserRequest) -> OrchestratorResponse:
        """处理用户请求"""
        start_time = time.time()

        try:
            # 1. 解析意图，拆分任务
            subtasks = await self._analyze_and_split(request)

            if not subtasks:
                return OrchestratorResponse(
                    status="error",
                    error_message="无法识别请求类型",
                    latency_ms=(time.time() - start_time) * 1000
                )

            # 2. 并行分发任务
            responses = await self._dispatch_parallel(subtasks)

            # 3. 汇总结果
            final_result = await self._aggregate(responses)

            latency = (time.time() - start_time) * 1000

            return OrchestratorResponse(
                status="success",
                result=final_result,
                workers_used=[r.worker_type for r in responses if r.success],
                latency_ms=latency
            )

        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return OrchestratorResponse(
                status="error",
                error_message=str(e),
                latency_ms=latency
            )

    async def _analyze_and_split(self, request: UserRequest) -> List[SubTask]:
        """分析意图并拆分任务"""
        # 根据请求类型确定任务
        request_type = request.request_type or "search"

        subtasks = []

        if request_type == "post":
            # 发布帖子需要审核
            subtasks.append(SubTask(
                task_id=str(uuid.uuid4()),
                task_type=TaskType.MODERATION,
                worker_type=WorkerType.CONTENT_MODERATOR,
                payload={"content": request.query, "user_id": request.user_id}
            ))

        elif request_type == "search":
            # 搜索需要语义搜索和推荐
            subtasks.append(SubTask(
                task_id=str(uuid.uuid4()),
                task_type=TaskType.SEARCH,
                worker_type=WorkerType.SEMANTIC_SEARCHER,
                payload={"query": request.query, "top_k": 10}
            ))
            subtasks.append(SubTask(
                task_id=str(uuid.uuid4()),
                task_type=TaskType.RECOMMEND,
                worker_type=WorkerType.RECOMMENDATION_ENGINE,
                payload={"user_id": request.user_id or "anonymous"}
            ))

        elif request_type == "recommend":
            # 推荐只需推荐Worker
            subtasks.append(SubTask(
                task_id=str(uuid.uuid4()),
                task_type=TaskType.RECOMMEND,
                worker_type=WorkerType.RECOMMENDATION_ENGINE,
                payload={"user_id": request.user_id or "anonymous"}
            ))

        else:
            # 未知类型，默认做搜索
            subtasks.append(SubTask(
                task_id=str(uuid.uuid4()),
                task_type=TaskType.SEARCH,
                worker_type=WorkerType.SEMANTIC_SEARCHER,
                payload={"query": request.query or "", "top_k": 10}
            ))

        return subtasks

    async def _dispatch_parallel(self, subtasks: List[SubTask]) -> List[WorkerResponse]:
        """并行分发任务"""
        tasks = []
        for subtask in subtasks:
            worker = self.workers.get(subtask.worker_type)
            if worker:
                tasks.append(worker.execute(subtask.task_id, subtask.payload))

        # 并行执行
        responses = await asyncio.gather(*tasks, return_exceptions=True)

        # 处理异常
        results = []
        for i, resp in enumerate(responses):
            if isinstance(resp, Exception):
                results.append(WorkerResponse(
                    success=False,
                    task_id=subtasks[i].task_id,
                    worker_type=subtasks[i].worker_type,
                    error=str(resp)
                ))
            else:
                results.append(resp)

        return results

    async def _aggregate(self, responses: List[WorkerResponse]) -> Dict[str, Any]:
        """汇总结果"""
        result = {
            "search_results": [],
            "recommendations": [],
            "moderation": None,
            "summary": ""
        }

        for resp in responses:
            if not resp.success:
                continue

            output = resp.output or {}

            if resp.worker_type == WorkerType.SEMANTIC_SEARCHER:
                result["search_results"] = output.get("results", [])
                result["expanded_query"] = output.get("expanded_query", "")

            elif resp.worker_type == WorkerType.RECOMMENDATION_ENGINE:
                result["recommendations"] = output.get("recommendations", [])

            elif resp.worker_type == WorkerType.CONTENT_MODERATOR:
                result["moderation"] = output

        # 生成摘要
        search_count = len(result["search_results"])
        rec_count = len(result["recommendations"])
        result["summary"] = f"找到 {search_count} 条搜索结果，推荐 {rec_count} 条帖子"

        return result
