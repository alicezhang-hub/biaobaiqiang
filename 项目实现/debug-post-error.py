# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import json

print("=" * 60)
print("[DEBUG] Direct API Test - Getting Real Error Info")
print("=" * 60)

API_URL = "http://localhost:8000/v1/posts"
AUTHOR_ID = "demo_user"

print("\n[TEST 1] Check if backend is running...")
try:
    response = requests.get("http://localhost:8000/v1/posts", params={"page": 1, "page_size": 1}, timeout=5)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print("✓ Backend is RUNNING")
        data = response.json()
        print(f"Total posts: {data['data']['pagination']['total']}")
    else:
        print("✗ Backend error")
        sys.exit(1)
except Exception as e:
    print(f"✗ Backend NOT running: {e}")
    print("\n[ERROR] You must start the backend server first!")
    print("Run this command in terminal:")
    print('cd backend && python -c "import uvicorn; uvicorn.run(\'main:app\', host=\'0.0.0.0\', port=8000)"')
    sys.exit(1)

print("\n" + "=" * 60)
print("[TEST 2] Try to create a SIMPLE text post")
print("=" * 60)

try:
    # Minimal data - just content
    post_data = {
        "content": "Hello World Test",
        "type": "share",
        "media_urls": [],
        "tags": [],
        "is_anonymous": False
    }

    print(f"\nSending POST request to:")
    print(f"URL: {API_URL}?author_id={AUTHOR_ID}")
    print(f"Data: {json.dumps(post_data, ensure_ascii=False)}")

    response = requests.post(
        f"{API_URL}?author_id={AUTHOR_ID}",
        json=post_data,
        timeout=10
    )

    print(f"\nHTTP Status Code: {response.status_code}")
    print(f"Response Headers:")
    for key, value in response.headers.items():
        if 'content' in key.lower():
            print(f"  {key}: {value}")

    print(f"\nRaw Response Text:")
    print(response.text[:500])

    try:
        result = response.json()
        print(f"\nParsed JSON Response:")
        print(json.dumps(result, indent=2, ensure_ascii=False))

        if response.status_code == 200:
            print("\n✅ SUCCESS! Post created")
            if result.get('data') and result['data'].get('post_id'):
                print(f"Post ID: {result['data']['post_id']}")
        else:
            print(f"\n❌ FAILED! Error code: {response.status_code}")
            if result.get('detail'):
                print(f"Error detail: {result['detail']}")
            elif result.get('message'):
                print(f"Error message: {result['message']}")

    except Exception as parse_error:
        print(f"\n⚠️ Could not parse JSON: {parse_error}")

except requests.exceptions.ConnectionError as e:
    print(f"\n❌ CONNECTION ERROR: Cannot connect to backend!")
    print(f"Error: {e}")
    print("\n[Solution]")
    print("1. Make sure backend is running on port 8000")
    print("2. Check if firewall is blocking the connection")

except requests.exceptions.Timeout as e:
    print(f"\n❌ TIMEOUT: Request took too long!")
    print(f"Error: {e}")

except Exception as e:
    print(f"\n❌ UNEXPECTED ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("[TEST 3] Try with different author_id format")
print("=" * 60)

try:
    test_ids = ["demo_user", "test_user", "user123", None]

    for test_id in test_ids:
        print(f"\nTrying author_id = {test_id}")

        params = {}
        if test_id:
            params["author_id"] = test_id

        response = requests.post(
            API_URL,
            params=params,
            json={"content": "test", "type": "share", "media_urls": [], "tags": [], "is_anonymous": False},
            timeout=5
        )

        print(f"  Status: {response.status_code} - ", end="")
        if response.status_code == 200:
            print("✓ OK")
            break
        else:
            try:
                err = response.json()
                print(f"✗ Error: {err.get('detail', err.get('message', response.text[:100]))}")
            except:
                print(f"✗ Error: {response.text[:100]}")

except Exception as e:
    print(f"\nTest 3 failed: {e}")

print("\n" + "=" * 60)
print("[DONE]")
print("=" * 60)
print("\n[IMPORTANT]")
print("If you see errors above, copy them and send to me.")
print("This will help me fix the exact issue!")
