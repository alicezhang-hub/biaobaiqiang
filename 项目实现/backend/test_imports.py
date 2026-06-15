import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'lib')

try:
    print("Importing smart_search...", flush=True)
    from smart_search import SmartSearchEngine, SemanticEngine
    print("[OK] Smart search imported", flush=True)

    engine = SmartSearchEngine(use_llm=False)
    print("[OK] Engine created", flush=True)

    result = engine.understand_intent("学习搭子")
    print(f"[OK] Intent: {result.keywords}", flush=True)
    print(f"  Synonyms: {result.synonyms[:5]}", flush=True)
    print(f"  Type: {result.post_type}", flush=True)
    print(f"  Action: {result.action}", flush=True)

except Exception as e:
    import traceback
    print(f"[ERROR] {e}", flush=True)
    traceback.print_exc()