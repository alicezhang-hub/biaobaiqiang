"""测试AI工作流API"""
import urllib.request
import json
import urllib.parse

def test_api():
    base_url = "http://localhost:8000"

    # 测试1: 健康检查
    print("=" * 60)
    print("测试1: 健康检查")
    print("-" * 60)
    try:
        req = urllib.request.urlopen(f"{base_url}/health")
        print(json.loads(req.read()))
    except Exception as e:
        print(f"错误: {e}")

    # 测试2: 获取帖子列表
    print("\n" + "=" * 60)
    print("测试2: 获取帖子列表")
    print("-" * 60)
    try:
        req = urllib.request.urlopen(f"{base_url}/v1/posts")
        data = json.loads(req.read())
        print(f"帖子数量: {data['data']['pagination']['total']}")
        for post in data['data']['list'][:2]:
            print(f"  - [{post['type']}] {post['content'][:30]}...")
    except Exception as e:
        print(f"错误: {e}")

    # 测试3: AI工作流 (核心功能)
    print("\n" + "=" * 60)
    print("测试3: AI工作流 - 食堂推荐查询")
    print("-" * 60)
    query = "帮我看看有没有好吃的食堂推荐"
    encoded_query = urllib.parse.quote(query)
    try:
        req = urllib.request.urlopen(f"{base_url}/v1/ai/workflow?query={encoded_query}")
        data = json.loads(req.read())

        print(f"\n📥 用户Query: {data['data']['query']}")

        intent = data['data']['intent']
        print(f"\n[H] LLM理解意图:")
        print(f"   意图类型: {intent['intent_type']}")
        print(f"   动作: {intent['action']}")
        print(f"   关键词: {intent['entities'].get('keywords', [])}")
        print(f"   置信度: {intent.get('confidence', 0)}")

        optimized = data['data']
        print(f"\n[J] LLM优化代码:")
        print(f"   SQL: {optimized.get('optimized_sql', 'N/A')[:100]}...")
        print(f"   优化点: {optimized.get('optimizations', [])}")

        posts = data['data'].get('posts', [])
        print(f"\n[Tool] 数据库查询结果:")
        print(f"   找到 {len(posts)} 条相关帖子:")
        for p in posts[:3]:
            print(f"     - {p['content'][:40]}... (点赞:{p['like_count']})")

        log = data['data'].get('execution_log', [])
        print(f"\n📊 执行日志 ({len(log)} 个节点):")
        for entry in log:
            node = entry.get('node', '')
            step = entry.get('step', '')
            print(f"   ✅ {node} - {step}")

        print("\n✅ AI工作流执行成功！")

    except Exception as e:
        print(f"错误: {e}")

if __name__ == "__main__":
    test_api()
