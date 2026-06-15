"""auth 全接口 e2e（inline 版，绕过 sandbox 文件缓存）"""
import json, uuid, subprocess, time, sys

BASE = "http://127.0.0.1:8001"
CWD = r"d:\大学\课程\零代码\biaobaiqiang\xiaoyuanbiaobaiqiang\项目实现\backend"


def call(args, timeout=15):
    r = subprocess.run(args, capture_output=True, timeout=timeout, cwd=CWD)
    out = r.stdout.decode("utf-8", errors="replace").strip()
    return out if out else "{}"


def post(path, body=None, token=None, timeout=15):
    a = ["curl.exe", "-s", "-m", str(timeout), "-X", "POST"]
    if token:
        a += ["-H", f"Authorization: Bearer {token}"]
    if body is not None:
        open("_b.json", "w", encoding="utf-8").write(json.dumps(body, ensure_ascii=False))
        a += ["-H", "Content-Type: application/json", "--data-binary", "@_b.json"]
    a.append(f"{BASE}{path}")
    return call(a, timeout)


def get(path, token=None, timeout=15):
    a = ["curl.exe", "-s", "-m", str(timeout)]
    if token:
        a += ["-H", f"Authorization: Bearer {token}"]
    a.append(f"{BASE}{path}")
    return call(a, timeout)


acc = "u_e_" + uuid.uuid4().hex[:8]
results = []


def step(n, name, raw):
    print(f"\n[{n}] {name}")
    print(f"    {raw[:300]}")
    results.append((n, name, raw))


# 1
r = post("/v1/auth/register", {"account": acc, "password": "hello123", "nickname": "E2E"})
step(1, f"注册 {acc}", r)
try:
    j = json.loads(r)
    alice_token = j["token"]
except Exception as e:
    print("FAIL register:", e)
    sys.exit(1)

# 2
r = post("/v1/auth/login", {"account": acc, "password": "hello123"})
step(2, "登录", r)
alice_token = json.loads(r)["token"]

# 3
r = post("/v1/auth/login", {"account": acc, "password": "wrong"})
step(3, "错密码", r)

# 4
r = get("/v1/auth/check", token=alice_token)
step(4, "/auth/check", r)

# 5
r = get("/v1/auth/me", token=alice_token)
step(5, "/auth/me", r)

# 6
r = post("/v1/auth/guest", {"nickname": "路人甲"})
step(6, "游客登录", r)

# 7
phone = "138" + uuid.uuid4().hex[:8]
r = post("/v1/auth/sms/send", {"phone": phone})
step(7, "发送短信", r)

# 8
r = post("/v1/auth/sms/verify", {"phone": phone, "code": "123456"})
step(8, f"短信登录 {phone}", r)

# 9
r = post("/v1/auth/wechat/qr", {})
step(9, "微信 ticket", r)
ticket = json.loads(r)["ticket"]

# 10
r = post("/v1/auth/wechat/callback", {"ticket": ticket})
step(10, "微信回调", r)

# 11
r = post("/v1/auth/logout", token=alice_token)
step(11, "注销", r)

# 12
r = get("/v1/auth/me", token=alice_token)
step(12, "注销后再访问 /auth/me", r)

# 写日志
log = []
ok = 0
for n, name, raw in results:
    j = {}
    try:
        j = json.loads(raw)
    except Exception:
        pass
    if j.get("token") or (j.get("logged_in") is True) or j.get("detail") in (
        "账号不存在或密码不对", "未登录或登录已过期"
    ) or j.get("ok") is True:
        log.append(f"[{n}] ✅ {name}")
        ok += 1
    elif "user" in j or "ticket" in j or "qr_payload" in j or j.get("ok") is True:
        log.append(f"[{n}] ✅ {name}")
        ok += 1
    else:
        log.append(f"[{n}] ? {name}  raw={raw[:200]}")

log.append(f"\n=== 12 个接口验证完成，{ok} 个看起来正常 ===")
text = "\n".join(log)
print("\n" + text)
open("_auth_log.txt", "w", encoding="utf-8").write(text)
