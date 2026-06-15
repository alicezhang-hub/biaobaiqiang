"""AI 聊天 e2e：验证不同 query → 关联对应类型"""
import subprocess, json, os
os.environ["PYTHONIOENCODING"] = "utf-8"
BASE = "http://127.0.0.1:8001"


def curl(method, path, body=None, query=""):
    cmd = ["curl.exe", "-s", "-m", "30", "-X", method]
    if body is not None:
        with open("_tmp.json", "w", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False)
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@_tmp.json"]
    cmd.append(f"{BASE}{path}{query}")
    r = subprocess.run(cmd, capture_output=True, timeout=60)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else f"ERR:{r.stderr}"


# 测不同 query
queries = [
    ("想看表白墙", "confession"),
    ("推荐点好吃的", "share"),       # 美食 → share
    ("想找学习搭子一起复习", "activity"),  # 搭子 → activity
    ("有没有人一起约跑步", "activity"),
    ("看看有没有失物招领", "lost"),
    ("最近心情不太好", "chitchat"),
    ("求一份产品实习简历", "help"),
    ("随便推荐点帖子", None),       # 不限类型
    ("出二手iPad", "secondhand"),
    ("食堂推荐", "share"),
    ("吐槽一下", "rant"),
    ("考研数学130经验", "share"),
]

for q, expected in queries:
    r = json.loads(curl("POST", "/v1/chat/send", {
        "user_id": "demo_user", "message": q, "session_id": "e2e_chat_001"
    }))
    intent = r.get("intent", {}).get("primary_intent", "?")
    pt = r.get("intent", {}).get("post_type") or "-"
    workers = r.get("workers_used", [])
    recs = r.get("reply", {}).get("recommended_posts", [])
    rec_types = ",".join(set(x.get("type", "") for x in recs)) or "-"
    ok = "✅" if (expected is None or pt == expected) else "❌"
    print(f"{ok} 预期={str(expected):12s} 实测 intent={intent:14s} post_type={pt:12s} rec_types=[{rec_types}] | {q}")
    if recs:
        for x in recs[:2]:
            print(f"      ↳ [{x.get('type','?'):12s}] {x.get('content','')[:40]}...")


print("\n=== DONE ===")
