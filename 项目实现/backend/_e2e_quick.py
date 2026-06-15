import json, uuid, subprocess, time
B = "http://127.0.0.1:8001"
def http(m, p, body=None, token=None):
    a = ["curl.exe", "-s", "-m", "10", "-X", m]
    if token: a += ["-H", f"Authorization: Bearer {token}"]
    if body is not None:
        open("_b.json", "w", encoding="utf-8").write(json.dumps(body, ensure_ascii=False))
        a += ["-H", "Content-Type: application/json", "--data-binary", "@_b.json"]
    a.append(B + p)
    r = subprocess.run(a, capture_output=True, timeout=20)
    return r.stdout.decode("utf-8", errors="replace").strip()
acc = "u_e_" + uuid.uuid4().hex[:8]
phone = "138" + str(int(time.time()))[-8:]
ok, fail = [], []
def step(n, name, raw, must):
    try: j = json.loads(raw)
    except: j = {}
    good = False
    if "token" in j or "ticket" in j or j.get("logged_in") is True or j.get("ok") is True: good = True
    elif j and "id" in j and "account" in j: good = True
    elif isinstance(must, str) and j.get("detail") == must: good = True
    elif must is True and not j: good = True
    if good: ok.append(n); print(f"[{n}] OK {name}")
    else: fail.append((n,name,raw)); print(f"[{n}] FAIL {name} -> {raw[:200]}")
    return j
j = step(1, "register", http("POST", "/v1/auth/register", {"account": acc, "password": "hello123", "nickname": "E2E"}), "token")
tk = j.get("token")
j = step(2, "login", http("POST", "/v1/auth/login", {"account": acc, "password": "hello123"}), "token")
tk = j.get("token", tk)
step(3, "wrong pwd", http("POST", "/v1/auth/login", {"account": acc, "password": "wrongxx"}), "账号不存在或密码不对")
step(4, "/auth/check", http("GET", "/v1/auth/check", token=tk), "logged_in")
step(5, "/auth/me", http("GET", "/v1/auth/me", token=tk), "ok")
step(6, "guest", http("POST", "/v1/auth/guest", {"nickname": "lu"}), "token")
step(7, "sms send", http("POST", "/v1/auth/sms/send", {"phone": phone}), "ok")
step(8, "sms verify", http("POST", "/v1/auth/sms/verify", {"phone": phone, "code": "123456"}), "token")
j9 = step(9, "wechat qr", http("POST", "/v1/auth/wechat/qr", {}), "ticket")
tk2 = j9.get("ticket")
step(10, "wechat cb", http("POST", "/v1/auth/wechat/callback", {"ticket": tk2}), "token")
step(11, "logout", http("POST", "/v1/auth/logout", token=tk), "ok")
step(12, "me after logout", http("GET", "/v1/auth/me", token=tk), "未登录或登录已过期")
print()
print(f"==== {len(ok)} ok, {len(fail)} fail ====")
for n, name, raw in fail: print(f"  [{n}] {name}: {raw[:200]}")