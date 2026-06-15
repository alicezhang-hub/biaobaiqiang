"""Simple test - check scores and ranking"""
import requests

def clean(text):
    return ''.join(c if ord(c) < 0xffff else '?' for c in str(text))

print("=== Testing Improved Search ===\n")

url = "http://localhost:8000/v1/ai/workflow"

# Test 1: 学习搭子
print("TEST: 学习搭子")
resp = requests.get(url, params={"query": "学习搭子"}, timeout=10)
data = resp.json()

if data.get("code") == 0:
    posts = data["data"]["posts"]
    intent = data["data"]["intent"]

    keywords = intent.get("entities", {}).get("keywords", [])
    all_terms = intent.get("entities", {}).get("all_search_terms", [])
    post_type = intent.get("entities", {}).get("type")

    print(f"Keywords: {keywords}")
    print(f"Post Type Expected: {post_type}")
    print(f"Total Posts: {len(posts)}\n")

    print("Ranking:")
    for i, post in enumerate(posts, 1):
        content = clean(post.get('content', ''))[:60]
        score = post.get('_relevance_score', 0)
        ptype = post.get('type', '')
        likes = post.get('like_count', 0)

        # Check relevance
        has_learning = any(k in content for k in ['学习', '复习', '自习'])
        print(f"{i}. Score:{score:.1f} | Type:{ptype} | Likes:{likes} | Relevant:{has_learning}")
        print(f"   {content}...")

print("\n" + "="*50 + "\n")

# Test 2: 好吃的推荐
print("TEST: 好吃的推荐")
resp = requests.get(url, params={"query": "好吃的推荐"}, timeout=10)
data = resp.json()

if data.get("code") == 0:
    posts = data["data"]["posts"]
    intent = data["data"]["intent"]

    keywords = intent.get("entities", {}).get("keywords", [])

    print(f"Keywords: {keywords}")
    print(f"Total Posts: {len(posts)}\n")

    print("Ranking:")
    for i, post in enumerate(posts[:5], 1):
        content = clean(post.get('content', ''))[:60]
        score = post.get('_relevance_score', 0)
        ptype = post.get('type', '')

        has_food = any(k in content for k in ['美食', '好吃', '食堂', '餐厅', '推荐'])
        print(f"{i}. Score:{score:.1f} | Type:{ptype} | Relevant:{has_food}")
        print(f"   {content}...")