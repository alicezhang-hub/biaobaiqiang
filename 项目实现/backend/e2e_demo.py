"""端到端冒烟：发布→列表→我的→编辑→删除→权限校验"""
import subprocess, json, os, sys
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


def show(n, title):
    print(f"\n=== [{n}] {title} ===")


show(1, "登录")
r = json.loads(curl("POST", "/v1/user/login", {"code": "smoke_demo_001"}))
UID = r["user_id"]; print(f"UID={UID}")

show(2, "发布")
r = json.loads(curl("POST", f"/v1/posts?author_id={UID}", {
    "content": "smoke 测试帖子 v2", "type": "post", "media_urls": [],
    "tags": ["smoke"], "is_anonymous": False,
}))
PID = r["data"]["post_id"]; print(f"PID={PID}")

show(3, "列表能看到")
r = json.loads(curl("GET", "/v1/posts?page=1&page_size=20"))
ids = [p["id"] for p in r["data"]["list"]]
print(f"共 {len(ids)} 条, 含我={PID in ids}")

show(4, "我的发布")
r = json.loads(curl("GET", f"/v1/posts?author_id={UID}&page=1&page_size=20"))
mine = [p for p in r["data"]["list"] if p["author"]["id"] == UID]
print(f"我的帖子: {len(mine)} 条")
for p in mine: print(f"  - {p['content'][:30]}  tags={p['tags']}")

show(5, "编辑")
r = json.loads(curl("PUT", f"/v1/posts/{PID}", {
    "content": "smoke 已编辑 v2 ✅", "type": "post", "media_urls": [],
    "tags": ["smoke", "edited"], "is_anonymous": False,
}, query=f"?user_id={UID}"))
print(r)

show(6, "单帖确认改动")
r = json.loads(curl("GET", f"/v1/posts/{PID}"))
print(f"content = {r['data']['content']}")
print(f"tags    = {r['data']['tags']}")

show(7, "别人编辑 → 应 403")
r = curl("PUT", f"/v1/posts/{PID}", {"content": "x", "type": "post"}, query="?user_id=other_user_999")
print(r)

show(8, "删除")
r = json.loads(curl("DELETE", f"/v1/posts/{PID}?user_id={UID}"))
print(r)

show(9, "列表确认已删")
r = json.loads(curl("GET", "/v1/posts?page=1&page_size=20"))
ids = [p["id"] for p in r["data"]["list"]]
print(f"含 {PID[:8]}? → {PID in ids} (期望 False)")

print("\n=== ALL DONE ===")
