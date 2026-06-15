"""快速测试API接口"""
import requests
import json

base_url = "http://localhost:8000"

test_cases = [
    ("学习搭子", "找学习伙伴"),
    ("好吃的推荐", "美食推荐"),
    ("夜跑组队", "运动活动"),
    ("我想找人一起复习高数", "隐含意图")
]

print("=" * 70)
print("API接口测试")
print("=" * 70)

for query, desc in test_cases:
    print(f"\n{'='*70}")
    print(f"测试: {query} ({desc})")
    print("-" * 70)

    try:
        url = f"{base_url}/api/ai/workflow"
        params = {"query": query}

        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data.get("code") == 0:
            intent = data.get("data", {}).get("intent", {})
            keywords = intent.get("entities", {}).get("keywords", [])
            all_terms = intent.get("entities", {}).get("all_search_terms", [])
            posts_count = len(data.get("data", {}).get("posts", []))

            print(f"[OK] Success!")
            print(f"   Keywords: {keywords[:5]}")
            print(f"   Extended terms: {all_terms[:8]}")
            print(f"   Posts count: {posts_count}")
        else:
            print(f"[FAIL] Error: {data.get('message', 'Unknown error')}")
            print(f"   Response: {json.dumps(data, ensure_ascii=False)[:200]}")

    except Exception as e:
        print(f"[ERROR] Exception: {e}")

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)