"""
LLM API 客户端 - 安全封装
支持 OpenAI 兼容接口（通义千问、OpenAI 等）
"""

import json
import asyncio
import aiohttp
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from config import config


@dataclass
class LLMResponse:
    """LLM 响应数据类"""
    content: str
    model: str
    usage: Dict[str, int]
    finish_reason: str
    raw_response: Optional[Dict] = None


class LLMClient:
    """
    安全的 LLM API 客户端

    特性：
    - 异步请求支持
    - 自动重试机制
    - 超时控制
    - 错误处理和日志记录
    - API Key 安全管理
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None
    ):
        """
        初始化 LLM 客户端

        Args:
            api_key: API 密钥（不传则从配置文件读取）
            base_url: API 基础 URL
            model: 模型名称
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        self.api_key = api_key or config.llm_api_key
        self.base_url = (base_url or config.llm_api_base_url).rstrip('/')
        self.model = model or config.llm_model
        self.timeout = timeout or config.llm_timeout
        self.max_retries = max_retries or config.llm_max_retries

        # 验证必要参数
        if not self.api_key:
            raise ValueError("API Key 未配置，请检查 .env 文件")

        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建 HTTP 会话"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            self._session = aiohttp.ClientSession(
                headers=headers,
                timeout=timeout
            )
        return self._session

    async def close(self):
        """关闭 HTTP 会话"""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    async def chat(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> str:
        """
        发送聊天请求

        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词（可选）
            temperature: 温度参数（0-2）
            max_tokens: 最大生成 token 数
            **kwargs: 其他 OpenAI API 参数

        Returns:
            模型生成的文本内容
        """
        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        response = await self.chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

        return response.content

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        发送完整的聊天补全请求

        Args:
            messages: 消息列表 [{"role": "user/system", "content": "..."}]
            temperature: 温度参数
            max_tokens: 最大 token 数
            **kwargs: 其他参数

        Returns:
            LLMResponse 对象
        """
        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }

        last_error = None

        for attempt in range(self.max_retries):
            try:
                session = await self._get_session()

                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()

                        return LLMResponse(
                            content=data["choices"][0]["message"]["content"],
                            model=data.get("model", self.model),
                            usage=data.get("usage", {}),
                            finish_reason=data["choices"][0].get("finish_reason", "stop"),
                            raw_response=data
                        )

                    elif response.status == 401:
                        raise PermissionError(
                            "API Key 无效或已过期！\n"
                            f"请检查 .env 文件中的 LLM_API_KEY 配置"
                        )

                    elif response.status == 429:
                        error_data = await response.json()
                        retry_after = error_data.get("headers", {}).get(
                            "retry-after", 5
                        )
                        print(f"[WARN] API 限流，{retry_after}秒后重试...")
                        await asyncio.sleep(retry_after)
                        continue

                    elif response.status >= 500:
                        error_text = await response.text()
                        raise ConnectionError(
                            f"API 服务错误 ({response.status}): {error_text}"
                        )

                    else:
                        error_data = await response.json()
                        raise RuntimeError(
                            f"API 请求失败: {error_data.get('error', {}).get('message', '未知错误')}"
                        )

            except asyncio.TimeoutError:
                last_error = TimeoutError(f"请求超时 ({self.timeout}秒)")
                print(f"[ERROR] 第 {attempt + 1} 次尝试超时")

            except aiohttp.ClientError as e:
                last_error = ConnectionError(f"网络错误: {str(e)}")
                print(f"[ERROR] 网络错误: {e}")

            except Exception as e:
                last_error = e
                print(f"[ERROR] 未知错误: {e}")

            if attempt < self.max_retries - 1:
                wait_time = (attempt + 1) * 2
                print(f"[INFO] {wait_time}秒后重试... ({attempt + 1}/{self.max_retries})")
                await asyncio.sleep(wait_time)

        raise last_error or RuntimeError("所有重试均失败")

    async def structured_output(
        self,
        prompt: str,
        output_format: Dict[str, Any],
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        请求结构化输出（JSON 格式）

        Args:
            prompt: 用户提示词
            output_format: 期望的输出格式示例
            system_prompt: 系统提示词

        Returns:
            解析后的字典
        """
        format_instruction = (
            "\n\n请严格按照以下 JSON 格式返回结果：\n"
            f"{json.dumps(output_format, ensure_ascii=False, indent=2)}\n\n"
            "只返回 JSON，不要包含其他文字。"
        )

        full_system_prompt = """你是一个专业的 AI 助手。
你的任务是分析用户输入并返回结构化的 JSON 数据。

重要规则：
1. 必须返回有效的 JSON 格式
2. 不要添加任何额外的解释或说明
3. 所有文本使用中文
4. 数值类型保持为数字，不要用字符串"""

        if system_prompt:
            full_system_prompt += "\n\n" + system_prompt

        response_text = await self.chat(
            prompt=prompt + format_instruction,
            system_prompt=full_system_prompt,
            temperature=0.3  # 降低温度以获得更确定性的输出
        )

        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # 尝试提取 JSON 部分
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                raise ValueError(
                    f"模型返回的不是有效的 JSON:\n{response_text[:500]}"
                )


# 单例实例（延迟初始化）
_llm_client_instance: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """
    获取全局 LLM 客户端实例（单例模式）

    Returns:
        LLMClient 实例
    """
    global _llm_client_instance

    if _llm_client_instance is None:
        _llm_client_instance = LLMClient()

    return _llm_client_instance


async def close_llm_client():
    """关闭全局 LLM 客户端"""
    global _llm_client_instance

    if _llm_client_instance:
        await _llm_client_instance.close()
        _llm_client_instance = None


if __name__ == "__main__":
    import asyncio

    async def test():
        client = LLMClient()

        try:
            print("=" * 60)
            print("测试 LLM API 连接")
            print("=" * 60)

            # 测试简单对话
            print("\n[TEST 1] 简单对话...")
            response = await client.chat("你好，请用一句话介绍你自己")
            print(f"[SUCCESS] 回复: {response[:100]}...")

            # 测试结构化输出
            print("\n[TEST 2] 结构化输出...")
            result = await client.structured_output(
                prompt="分析这句话的意图：我想找学习搭子一起复习高数",
                output_format={
                    "intent_type": "query_post",
                    "entities": {
                        "keywords": ["学习", "搭子"],
                        "type": "activity"
                    },
                    "action": "search"
                }
            )
            print(f"[SUCCESS] 结果:")
            print(json.dumps(result, ensure_ascii=False, indent=2))

            print("\n[SUCCESS] 所有测试通过！")

        except Exception as e:
            print(f"\n[ERROR] 测试失败: {e}")
        finally:
            await client.close()

    asyncio.run(test())