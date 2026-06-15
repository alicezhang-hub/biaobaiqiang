"""快速测试 LLM API 连接"""
import sys
sys.path.insert(0, '.')

import asyncio
from llm_client import LLMClient

async def test():
    print("=" * 60)
    print("LLM API 连接测试")
    print("=" * 60)

    try:
        client = LLMClient()
        print("\n[1/3] 测试简单对话...")
        response = await client.chat("你好，请用一句话介绍你自己")
        print(f"✅ 成功！回复: {response[:150]}...")

        print("\n[2/3] 测试结构化输出（意图识别）...")
        result = await client.structured_output(
            prompt="分析：我想找学习搭子一起复习高数",
            output_format={
                "intent_type": "query_post",
                "entities": {
                    "keywords": ["学习", "搭子"],
                    "type": "activity"
                },
                "action": "search"
            }
        )
        print(f"✅ 成功！结果:")
        import json
        print(json.dumps(result, ensure_ascii=False, indent=2))

        print("\n[3/3] 所有测试通过！")
        return True

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'client' in locals():
            await client.close()

if __name__ == "__main__":
    success = asyncio.run(test())
    sys.exit(0 if success else 1)