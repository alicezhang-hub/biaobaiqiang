"""简单API测试"""
import sys
sys.path.insert(0, '.')

import requests
import json

print("Testing API...")

try:
    url = "http://localhost:8000/api/ai/workflow"
    params = {"query": "test"}

    print(f"Requesting: {url}")
    response = requests.get(url, params=params, timeout=5)

    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")

except requests.exceptions.ConnectionError:
    print("ERROR: Cannot connect to server. Is it running?")
except Exception as e:
    print(f"ERROR: {e}")