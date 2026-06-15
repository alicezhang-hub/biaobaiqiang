import requests
import sys

sys.stdout.reconfigure(encoding='utf-8')

print("Testing AI API on port 8001...", flush=True)
try:
    r = requests.get("http://localhost:8001/v1/ai/workflow", params={"query": "学习搭子"}, timeout=15, allow_redirects=False)
    print(f"Status: {r.status_code}", flush=True)
    print(f"Response length: {len(r.text)}", flush=True)

    if r.status_code == 200:
        d = r.json()
        if d.get("code") == 0:
            posts = d["data"]["posts"]
            intent = d["data"]["intent"]
            keywords = intent.get("entities", {}).get("keywords", [])
            all_terms = intent.get("entities", {}).get("all_search_terms", [])

            print(f"\n[SUCCESS]", flush=True)
            print(f"Keywords: {keywords}", flush=True)
            print(f"All terms count: {len(all_terms)}", flush=True)
            print(f"Posts found: {len(posts)}", flush=True)

            for i, p in enumerate(posts[:3], 1):
                score = p.get('_relevance_score', 0)
                ptype = p.get('type', '')
                content = p.get('content', '')[:50]
                print(f"{i}. Score:{score} Type:{ptype}", flush=True)
                print(f"   {content}", flush=True)
        else:
            print(f"[ERROR] Code: {d.get('code')}, Message: {d.get('message', 'Unknown')}", flush=True)
    else:
        print(f"[HTTP ERROR] {r.text[:500]}", flush=True)

except Exception as e:
    print(f"[EXCEPTION] {e}", flush=True)