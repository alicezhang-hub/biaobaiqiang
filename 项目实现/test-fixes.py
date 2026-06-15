# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import json

print("=" * 70)
print("[TEST] AI Search Functionality Test")
print("=" * 70)

API_BASE = "http://localhost:8000/v1"

# Test cases for AI search
test_cases = [
    {
        "name": "Search: Learning Partner",
        "query": "有没有学习搭子",
        "expected_keywords": ["学习"]
    },
    {
        "name": "Search: Sports Buddy",
        "query": "想找跑步搭子一起运动",
        "expected_keywords": ["跑步", "运动"]
    },
    {
        "name": "Search: Food Recommendation",
        "query": "推荐好吃的食堂",
        "expected_keywords": ["食堂", "好吃"]
    },
    {
        "name": "Search: Movie Companion",
        "query": "有没有人想一起看电影",
        "expected_keywords": ["电影"]
    },
    {
        "name": "Search: Study Group",
        "query": "求图书馆自习伙伴",
        "expected_keywords": ["图书馆", "自习"]
    }
]

print("\n[TEST] Testing AI Search with various queries...\n")

for i, test in enumerate(test_cases, 1):
    print(f"\n{'='*50}")
    print(f"[Test {i}] {test['name']}")
    print(f"Query: {test['query']}")
    print("-" * 50)

    try:
        response = requests.get(
            f"{API_BASE}/ai/workflow",
            params={"query": test['query']}
        )

        if response.status_code == 200:
            data = response.json()
            intent = data.get('data', {}).get('intent', {})
            keywords = intent.get('entities', {}).get('keywords', [])
            action = intent.get('action', '')
            matched_topics = intent.get('entities', {}).get('matched_topics', [])

            print(f"[OK] Response received")
            print(f"     Action: {action}")
            print(f"     Keywords extracted: {keywords}")
            print(f"     Matched topics: {matched_topics}")

            # Check if expected keywords are found
            found = any(exp_kw in ' '.join(keywords) for exp_kw in test['expected_keywords'])
            if found:
                print(f"[PASS] ✓ Relevant keywords found!")
            else:
                print(f"[WARN] ⚠ Expected keywords: {test['expected_keywords']}")

            # Check posts returned
            posts = data.get('data', {}).get('posts', [])
            print(f"     Posts found: {len(posts)}")
            if len(posts) > 0:
                print(f"     First post preview: {posts[0].get('content', '')[:50]}...")

        else:
            print(f"[FAIL] HTTP Error: {response.status_code}")
            print(f"       Response: {response.text[:200]}")

    except Exception as e:
        print(f"[ERROR] Exception: {e}")

# Test basic post functionality
print("\n\n" + "=" * 70)
print("[TEST] Basic Post Functionality Test")
print("=" * 70)

try:
    print("\n[Test] Creating a simple text post...")
    post_data = {
        "content": "Test post after fix - " + __import__('datetime').datetime.now().strftime("%H:%M:%S"),
        "type": "share",
        "media_urls": [],
        "tags": [],
        "is_anonymous": False
    }

    response = requests.post(
        f"{API_BASE}/posts?author_id=demo_user",
        json=post_data
    )

    if response.status_code == 200:
        result = response.json()
        print(f"[PASS] ✓ Post created successfully!")
        print(f"       Post ID: {result['data']['post_id']}")
        print(f"       Created at: {result['data']['created_at']}")
    else:
        print(f"[FAIL] Post creation failed (HTTP {response.status_code})")
        print(f"       Error: {json.dumps(response.json(), ensure_ascii=False)}")

except Exception as e:
    print(f"[ERROR] Post creation error: {e}")

# Test post with image
print("\n\n" + "=" * 70)
print("[TEST] Post with Image Test")
print("=" * 70)

try:
    import base64

    # Create a small test image (1x1 pixel PNG)
    png_data = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==")
    image_base64 = base64.b64encode(png_data).decode('utf-8')

    print("\n[Test] Creating post with image...")
    post_with_image = {
        "content": "Test post WITH IMAGE - " + __import__('datetime').datetime.now().strftime("%H:%M:%S"),
        "type": "share",
        "media_urls": [{
            "type": "image",
            "url": f"data:image/png;base64,{image_base64}"
        }],
        "tags": ["image", "test"],
        "is_anonymous": False
    }

    response = requests.post(
        f"{API_BASE}/posts?author_id=demo_user",
        json=post_with_image
    )

    if response.status_code == 200:
        result = response.json()
        print(f"[PASS] ✓ Image post created successfully!")
        print(f"       Post ID: {result['data']['post_id']}")
        print(f"       Image data size: {len(image_base64)} chars ({len(image_base64)/1024:.2f} KB)")
    else:
        print(f"[FAIL] Image post failed (HTTP {response.status_code})")
        print(f"       Error: {json.dumps(response.json(), ensure_ascii=False)}")

except Exception as e:
    print(f"[ERROR] Image post error: {e}")
    import traceback
    traceback.print_exc()

print("\n\n" + "=" * 70)
print("[DONE] All Tests Completed!")
print("=" * 70)

print("\n[SUMMARY]")
print("--------")
print("✓ If all tests passed above, the fixes are working correctly!")
print("✓ You can now:")
print("  1. Create text posts normally")
print("  2. Create posts with images")
print("  3. Use AI search with accurate keyword extraction")
print("\n[NEXT STEPS]")
print("-----------")
print("1. Open http://localhost:8080/index.html in browser")
print("2. Press Ctrl+F5 to force refresh (clear cache)")
print("3. Test posting: Try both text and image posts")
print("4. Test AI search: Click AI assistant and search for '学习搭子'")
print("5. Verify search results are now relevant!")
