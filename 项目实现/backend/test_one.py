"""快速测试单条 query"""
import json, subprocess, os
os.environ["PYTHONIOENCODING"] = "utf-8"

def curl(method, path, body):
    with open("_q.json", "w", encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False)
    cmd = ["curl.exe", "-s", "-m", "30", "-X", method,
           "-H", "Content-Type: application/json",
           "--data-binary", "@_q.json",
           f"http://127.0.0.1:8001{path}"]
    r = subprocess.run(cmd, capture_output=True)
    return r.stdout.decode("utf-8", errors="replace")

# 测试多条
TEST = [
    "想找学习搭子一起复习",
    "有没有人一起约跑步",
    "想看表白墙",
    "看看有没有失物招领",
    "求一份产品实习简历",
    "随便推荐点帖子",
    "出二手iPad",
    "食堂推荐",
    "吐槽一下",
    "考研数学130经验",
]

LOG = r"d:\大学\课程\零代码\biaobaiqiang\xiaoyuanbiaobaiqiang\项目实现\backend\_log.txt"
with open(LOG, "w", encoding="utf-8") as f:
    for q in TEST:
        try:
            r = json.loads(curl("POST", "/v1/chat/send", {"user_id": "demo_user", "message": q}))
        except Exception as e:
            f.write(f"Q: {q}\n   ERR: {e}\n\n")
            continue
        i = r["intent"]
        rec_types = ",".join(set(p["type"] for p in r["reply"]["recommended_posts"])) or "-"
        f.write(f"Q: {q}\n")
        f.write(f"   intent={i['primary_intent']:14s} post_type={str(i.get('post_type')):12s} tags={i.get('tags')}\n")
        f.write(f"   rec_types=[{rec_types}]\n")
        for p in r["reply"]["recommended_posts"][:2]:
            f.write(f"      -> [{p['type']:12s}] {p['content'][:50]}\n")
        f.write(f"   reply: {r['reply']['text'][:80]}\n\n")
        f.flush()
print("done")

