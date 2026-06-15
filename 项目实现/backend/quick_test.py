import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print("Test 1: 学习搭子", flush=True)
try:
    r = requests.get("http://localhost:8000/v1/ai/workflow", params={"query": "学习搭子"}, timeout=15)
    print(f"Status: {r.status_code}", flush=True)
    d = r.json()
    if d.get("code") == 0:
        posts = d["data"]["posts"]
        print(f"Posts: {len(posts)}", flush=True)
        for i, p in enumerate(posts[:3], 1):
            score = p.get('_relevance_score', 0)
            ptype = p.get('type', '')
            content = p.get('content', '')[:50]
            print(f"{i}. Score:{score} Type:{ptype}", flush=True)
            print(f"   {content}", flush=True)
except Exception as e:
    print(f"Error: {e}", flush=True)

print("\nTest 2: 好吃的推荐", flush=True)
try:
    r = requests.get("http://localhost:8000/v1/ai/workflow", params={"query": "好吃的推荐"}, timeout=15)
    d = r.json()
    if d.get("code") == 0:
        posts = d["data"]["posts"]
        print(f"Posts: {len(posts)}", flush=True)
        for i, p in enumerate(posts[:3], 1):
            score = p.get('_relevance_score', 0)
            ptype = p.get('type', '')
            content = p.get('content', '')[:50]
            print(f"{i}. Score:{score} Type:{ptype}", flush=True)
            print(f"   {content}", flush=True)
except Exception as e:
    print(f"Error: {e}", flush=True)