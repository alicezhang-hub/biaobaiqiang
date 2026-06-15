# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import json
import base64
from datetime import datetime

print("=" * 60)
print("[TEST] Campus BBS - Post Function Test")
print(f"[TIME] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 60)

API_URL = "http://localhost:8000/v1/posts"
AUTHOR_ID = "demo_user"

# Test 1: Check backend connection
print("\n[TEST 1] Check backend connection...")
try:
    response = requests.get(f"http://localhost:8000/v1/posts", params={"page": 1, "page_size": 1})
    if response.status_code == 200:
        print("[OK] Backend is running (HTTP 200)")
        data = response.json()
        print(f"     Total posts: {data['data']['pagination']['total']}")
    else:
        print(f"[FAIL] Backend error (HTTP {response.status_code})")
except Exception as e:
    print(f"[FAIL] Cannot connect to backend: {e}")
    exit(1)

# Test 2: Text-only post
print("\n[TEST 2] Text-only post...")
try:
    data = {
        "content": "Test post (no image) - " + datetime.now().strftime("%H:%M:%S"),
        "type": "share",
        "media_urls": [],
        "tags": ["test"],
        "is_anonymous": False
    }

    response = requests.post(API_URL, params={"author_id": AUTHOR_ID}, json=data)

    if response.status_code == 200:
        result = response.json()
        print("[OK] Text post SUCCESS!")
        print(f"     Post ID: {result['data']['post_id']}")
        print(f"     Created: {result['data']['created_at']}")
    else:
        print(f"[FAIL] Post failed (HTTP {response.status_code})")
        print(f"     Error: {json.dumps(response.json(), ensure_ascii=False)}")

except Exception as e:
    print(f"[FAIL] Error: {e}")

# Test 3: Post with image
print("\n[TEST 3] Post with image...")
try:
    # Create a simple 1x1 pixel PNG (red)
    png_data = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
    )
    image_base64 = base64.b64encode(png_data).decode('utf-8')

    data = {
        "content": "Test post WITH IMAGE - " + datetime.now().strftime("%H:%M:%S"),
        "type": "share",
        "media_urls": [
            {
                "type": "image",
                "url": f"data:image/png;base64,{image_base64}"
            }
        ],
        tags: ["image", "test"],
        is_anonymous: False
    }

    print(f"     Image data size: {len(image_base64)} chars ({len(image_base64)/1024:.2f} KB)")

    response = requests.post(API_URL, params={"author_id": AUTHOR_ID}, json=data)

    if response.status_code == 200:
        result = response.json()
        print("[OK] Image post SUCCESS!")
        print(f"     Post ID: {result['data']['post_id']}")
        print(f"     Created: {result['data']['created_at']}")
    else:
        print(f"[FAIL] Post failed (HTTP {response.status_code})")
        error_data = response.json()
        print(f"     Error details:")
        print(json.dumps(error_data, indent=2, ensure_ascii=False))

except Exception as e:
    print(f"[FAIL] Error: {e}")
    import traceback
    traceback.print_exc()

# Test 4: Verify data persistence
print("\n[TEST 4] Verify data persistence...")
try:
    response = requests.get(f"http://localhost:8000/v1/posts", params={"page": 1, "page_size": 5})
    data = response.json()

    total_posts = data['data']['pagination']['total']
    latest_post = data['data']['list'][0] if data['data']['list'] else None

    print(f"     Total posts: {total_posts}")
    if latest_post:
        print(f"     Latest author: {latest_post['author']['nickname']}")
        print(f"     Latest content: {latest_post['content'][:50]}...")
        has_images = len(latest_post.get('media_urls', [])) > 0
        print(f"     Has images: {'YES' if has_images else 'NO'}")
        if has_images:
            print(f"     Image count: {len(latest_post['media_urls'])}")

except Exception as e:
    print(f"[FAIL] Verification error: {e}")

print("\n" + "=" * 60)
print("[DONE] All tests completed!")
print("=" * 60)
print("\n[INFO] If all tests passed above, the backend API is working perfectly.")
print("       The issue is likely in the browser/frontend:")
print("       1. Browser cached old code -> Press Ctrl+F5 to force refresh")
print("       2. JavaScript error -> Press F12 and check Console tab")
print("       3. Network/CORS issue -> Press F12 and check Network tab")
