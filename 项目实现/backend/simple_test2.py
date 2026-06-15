"""简单API测试 - 正确的URL"""
import sys
sys.path.insert(0, '.')

import requests
import json

print("Testing API with correct URL...")

try:
    # 前端使用的是 /v1 前缀
    url = "http://localhost:8000/v1/ai/workflow"
    params = {"query": "test"}

    print(f"Requesting: {url}")
    response = requests.get(url, params=params, timeout=10)

    print(f"Status: {response.status_code}")
    data = response.json()

    if data.get("code") == 0:
        print("[OK] Success!")
        print(f"Query: {data.get('data', {}).get('query')}")
        print(f"Posts count: {len(data.get('data', {}).get('posts', []))}")
    else:
        print(f"[FAIL] Error: {data}")

except requests.exceptions.ConnectionError:
    print("ERROR: Cannot connect to server")
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")