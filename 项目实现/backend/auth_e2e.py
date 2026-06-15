"""快速验证 auth API（多轮跑，每次随机账号）"""
import json, subprocess, time, os, uuid
os.environ["PYTHONIOENCODING"] = "utf-8"

BASE = "http://127.0.0.1:8001"
acc = f"u_{uuid.uuid4().hex[:10]}"


def call(method, path, body=None, token=None):
    args = ["curl.exe", "-s", "-m", "10", "-X", method]
    if token:
        args += ["-H", f"Authorization: Bearer {token}"]
    if body is not None:
        with open("_q.json", "w", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False)
        args += ["-H", "Content-Type: application/json", "--data-binary", "@_q.json"]
    args.append(f"{BASE}{path}")
    r = subprocess.run(args, capture_output=True)
    out = r.stdout.decode("utf-8", errors="replace").strip()
    return out if out else '{"detail":"[empty]"}'


def safe_json(method, path, body=None, token=None):
    raw = call(method, path, body, token)
    try:
        return json.loads(raw), None
    except Exception as e:
        return None, f"JSON解析失败 raw={raw[:300]!r} err={e}"


LOG = r"d:\大学\课程\零代码\biaobaiqiang\xiaoyuanbiaobaiqiang\项目实现\backend\_auth_log.txt"
lines = []
def w(s=""):
    print(s)
    lines.append(s)


def section(title):
    w("\n" + "=" * 60)
    w(f"  {title}")
    w("=" * 60)


def assert_ok(r, what):
    if r and "token" in r:
        w(f"  ✅ {what} OK")
    else:
        w(f"  ❌ {what} 失败: {r.get('detail') if r else '?'}")


section(f"1) 注册 {acc}（账号密码）")
r, err = safe_json("POST", "/v1/auth/register", {"account": acc, "password": "hello123", "nickname": "Test"})
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ❌ {r['detail']}")
else:
    w(f"  user_id:    {r['user']['id']}")
    w(f"  account:    {r['user']['account']}")
    w(f"  token:      {r['token'][:24]}...")
    w(f"  expires_at: {r['expires_at']}")
    w(f"  warn_renew: {r['warn_renew']}")
    alice_token = r["token"]

section("2) 用刚注册的账号登录")
r, err = safe_json("POST", "/v1/auth/login", {"account": acc, "password": "hello123"})
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ❌ {r['detail']}")
else: w(f"  ✅ token={r['token'][:24]}..."); alice_token = r.get("token", alice_token)

section("3) 错误密码登录（应被拒）")
r, err = safe_json("POST", "/v1/auth/login", {"account": acc, "password": "wrong"})
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ✅ 正确拒绝: {r['detail']}")
else: w(f"  ❌ 应该报错但成功")

section("4) /auth/check 验证 token")
r, err = safe_json("GET", "/v1/auth/check", token=alice_token)
if err: w(f"  ❌ {err}")
else: w(f"  logged_in={r.get('logged_in')}, days_left={r.get('days_left')}, warn_renew={r.get('warn_renew')}")

section("5) /auth/me 拿个人信息")
r, err = safe_json("GET", "/v1/auth/me", token=alice_token)
if err: w(f"  ❌ {err}")
else: w(f"  account={r.get('account')}, nickname={r.get('nickname')}, is_guest={r.get('is_guest')}")

section("6) 游客登录")
r, err = safe_json("POST", "/v1/auth/guest", {"nickname": "路人甲"})
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ❌ {r['detail']}")
else:
    w(f"  ✅ OK")
    w(f"  is_guest: {r.get('user',{}).get('is_guest')}, ttl_days: {r.get('user',{}).get('login_ttl_days')}")

section("7) 发送短信（演示桩）")
phone = f"138{int(time.time())%100000000:08d}"
r, err = safe_json("POST", "/v1/auth/sms/send", {"phone": phone})
if err: w(f"  ❌ {err}")
else: w(f"  msg: {r.get('msg')}")

section("8) 短信登录（手机号即账号）")
r, err = safe_json("POST", "/v1/auth/sms/verify", {"phone": phone, "code": "123456"})
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ❌ {r['detail']}")
else:
    w(f"  ✅ OK")
    w(f"  user.account: {r['user']['account']}, phone: {r['user']['phone']}")

section("9) 微信二维码 ticket")
r, err = safe_json("POST", "/v1/auth/wechat/qr", {})
if err: w(f"  ❌ {err}")
else:
    ticket = r.get("ticket", "")
    w(f"  ticket: {ticket[:24]}...")
    w(f"  expire_at: {r.get('expire_at')}")

section("10) 微信扫码确认（演示桩）")
r, err = safe_json("POST", "/v1/auth/wechat/callback", {"ticket": ticket})
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ❌ {r['detail']}")
else:
    w(f"  ✅ OK")
    w(f"  user.account: {r['user']['account']}")

section("11) 注销 alice")
r, err = safe_json("POST", "/v1/auth/logout", {}, alice_token)
if err: w(f"  ❌ {err}")
else: w(f"  注销结果: {r}")

section("12) 注销后用同一个 token 访问 /auth/me 应该 401")
r, err = safe_json("GET", "/v1/auth/me", token=alice_token)
if err: w(f"  ❌ {err}")
elif "detail" in r: w(f"  ✅ 正确拒绝: {r['detail']}")
else: w(f"  ❌ 没拒绝")

w("\n=== END ===")
with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
