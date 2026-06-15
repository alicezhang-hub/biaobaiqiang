"""
登录/注册/会话管理 API

支持：
  - 账号 + 密码（必选）
  - 手机号 + 验证码（演示桩：万能码 123456；真实部署需接短信网关）
  - 微信扫码（演示桩：扫码后前端拿到假 openid 回调；真实部署需微信开放平台资质）
  - 游客模式（生成临时 ID，不设密码，30 天有效）

所有写操作：密码 bcrypt 哈希、Token 写 session_token / session_expires_at
"""
import os
import re
import uuid
import secrets
import hashlib
import hmac
import secrets
import base64
import json
import time
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, Field, field_validator
from supabase import Client

from database import get_db  # noqa: E402

router = APIRouter()
logger = logging.getLogger(__name__)

# ============== 常量 ==============

ACCOUNT_RE = re.compile(r"^[A-Za-z0-9_\u4e00-\u9fa5]{2,32}$")
PHONE_RE = re.compile(r"^1[3-9]\d{9}$")
SESSION_TTL_DAYS = 30
WARN_TTL_DAYS = 10
GUEST_TTL_DAYS = 7  # 游客有效期短一些

# 演示用短信 / 微信桩（环境变量可覆盖）
DEMO_SMS_CODE = os.environ.get("DEMO_SMS_CODE", "123456")
DEMO_WECHAT_OPENID_PREFIX = os.environ.get("DEMO_WECHAT_PREFIX", "demo_wx_")

# 内存中的"假短信"（真实部署应放 Redis）
_SMS_STORE: Dict[str, Dict[str, Any]] = {}
# 内存中的"假微信扫码 ticket"
_WX_QR_STORE: Dict[str, Dict[str, Any]] = {}


# ============== Pydantic 模型 ==============

class RegisterReq(BaseModel):
    account: str = Field(..., min_length=2, max_length=32, description="账号")
    password: str = Field(..., min_length=6, max_length=64, description="密码")
    nickname: Optional[str] = Field(None, max_length=32)
    phone: Optional[str] = Field(None, description="可选手机号")
    sms_code: Optional[str] = Field(None, description="如绑定手机号必填")


class LoginReq(BaseModel):
    account: str = Field(..., min_length=2, max_length=64, description="账号/手机号")
    password: str = Field(..., min_length=6, max_length=64)
    remember_30d: bool = Field(True, description="是否30天免登录")


class GuestReq(BaseModel):
    nickname: Optional[str] = Field(None, max_length=16, description="可选昵称")


class PhoneLoginReq(BaseModel):
    phone: str
    sms_code: str
    remember_30d: bool = True


class WechatQrReq(BaseModel):
    """前端请求生成微信二维码 ticket"""
    pass


class WechatCallbackReq(BaseModel):
    """演示用：扫码后调用此接口确认登录"""
    ticket: str
    openid: Optional[str] = None  # 演示模式可由前端伪造


class SmsSendReq(BaseModel):
    phone: str

    @field_validator("phone")
    @classmethod
    def v_phone(cls, v):
        if not PHONE_RE.match(v):
            raise ValueError("手机号格式不对")
        return v


class SmsVerifyReq(BaseModel):
    phone: str
    code: str

    @field_validator("phone")
    @classmethod
    def v_phone(cls, v):
        if not PHONE_RE.match(v):
            raise ValueError("手机号格式不对")
        return v


class UserOut(BaseModel):
    id: str
    account: Optional[str] = None
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    phone: Optional[str] = None
    is_guest: bool = False
    login_ttl_days: int = 30
    created_at: Optional[str] = None
    last_login_at: Optional[str] = None
    session_expires_at: Optional[str] = None


class AuthResp(BaseModel):
    user: UserOut
    token: str
    expires_at: str  # ISO 时间
    warn_renew: bool  # True 表示距过期 < 10 天


# ============== 工具函数 ==============

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _hash_password(plain: str) -> str:
    """PBKDF2-HMAC-SHA256（标准库，120000 轮）+ 16 字节 salt。格式：pbkdf2$120000$<salt_b64>$<hash_b64>"""
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, 120_000, dklen=32)
    return f"pbkdf2$120000${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def _check_password(plain: str, stored: str) -> bool:
    if not stored or not stored.startswith("pbkdf2$"):
        return False
    try:
        _, iters, salt_b64, hash_b64 = stored.split("$", 3)
        salt = base64.b64decode(salt_b64)
        want = base64.b64decode(hash_b64)
        got = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, int(iters), dklen=len(want))
        return hmac.compare_digest(got, want)
    except Exception:
        return False


def _new_token() -> str:
    return secrets.token_urlsafe(32)


def _row_to_user(row: Dict[str, Any]) -> UserOut:
    return UserOut(
        id=row.get("id"),
        account=row.get("account"),
        nickname=row.get("nickname"),
        avatar=row.get("avatar"),
        phone=row.get("phone"),
        is_guest=bool(row.get("is_guest")),
        login_ttl_days=int(row.get("login_ttl_days") or 30),
        created_at=row.get("created_at"),
        last_login_at=row.get("last_login_at"),
        session_expires_at=row.get("session_expires_at"),
    )


def _build_session(user_id: str, db: Client, ttl_days: int = SESSION_TTL_DAYS) -> Dict[str, str]:
    token = _new_token()
    expires = _now() + timedelta(days=ttl_days)
    db.table("users").update({
        "session_token": token,
        "session_expires_at": _iso(expires),
        "last_login_at": _iso(_now()),
        "login_ttl_days": ttl_days,
    }).eq("id", user_id).execute()
    return {"token": token, "expires_at": _iso(expires)}


def _check_expiry(expires_at: Optional[str]) -> bool:
    if not expires_at:
        return False
    try:
        # 兼容 +00:00 / Z
        s = expires_at.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt > _now()
    except Exception:
        return False


def _rows(res) -> list:
    """supabase 错误响应是 dict 而非 list，做一层防御"""
    d = getattr(res, "data", None)
    if isinstance(d, list):
        return d
    if isinstance(d, dict) and d.get("message"):
        # 错误响应，记一行日志
        logger.warning("supabase error: %s", d.get("message"))
    return []


def _need_warn(expires_at: Optional[str]) -> bool:
    if not expires_at:
        return False
    try:
        s = expires_at.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = dt - _now()
        return 0 < delta.days <= WARN_TTL_DAYS
    except Exception:
        return False


async def _current_user(
    authorization: Optional[str] = Header(default=None),
    db: Client = Depends(get_db),
) -> Optional[Dict[str, Any]]:
    """从 Authorization: Bearer xxx 里取 token，验证有效期"""
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    if not token:
        return None
    res = db.table("users").select("*").eq("session_token", token).execute()
    if not res.data:
        return None
    user = res.data[0]
    if not _check_expiry(user.get("session_expires_at")):
        # 过期清理
        db.table("users").update({
            "session_token": None,
            "session_expires_at": None,
        }).eq("id", user["id"]).execute()
        return None
    return user


async def require_user(
    user: Optional[Dict[str, Any]] = Depends(_current_user),
) -> Dict[str, Any]:
    if not user:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    return user


# ============== 接口 ==============

@router.post("/auth/register", response_model=AuthResp)
async def register(body: RegisterReq, db: Client = Depends(get_db)):
    """账号+密码注册（可选绑定手机号）"""
    if not ACCOUNT_RE.match(body.account):
        raise HTTPException(400, "账号只能是 2-32 位中英文/数字/下划线")

    # 唯一性检查
    exists = db.table("users").select("id").eq("account", body.account).execute()
    if _rows(exists):
        raise HTTPException(400, "账号已存在")

    if body.phone:
        if not PHONE_RE.match(body.phone):
            raise HTTPException(400, "手机号格式不对")
        # 验证码（演示桩）
        if not body.sms_code or body.sms_code != DEMO_SMS_CODE:
            raise HTTPException(400, f"短信验证码不对（演示模式请用 {DEMO_SMS_CODE}）")
        pe = db.table("users").select("id").eq("phone", body.phone).execute()
        if _rows(pe):
            raise HTTPException(400, "该手机号已注册")

    uid = str(uuid.uuid4())
    insert_data = {
        "id": uid,
        "account": body.account,
        "password_hash": _hash_password(body.password),
        "nickname": body.nickname or f"同学_{body.account[:4]}",
        "avatar": "😊",
        "is_guest": False,
        "login_ttl_days": SESSION_TTL_DAYS,
        "created_at": _iso(_now()),
    }
    if body.phone:
        insert_data["phone"] = body.phone
    res = db.table("users").insert(insert_data).execute()
    if not res.data:
        raise HTTPException(500, "注册失败")
    user = res.data[0]

    sess = _build_session(user["id"], db, SESSION_TTL_DAYS)
    return AuthResp(
        user=_row_to_user(user),
        token=sess["token"],
        expires_at=sess["expires_at"],
        warn_renew=False,
    )


@router.post("/auth/login", response_model=AuthResp)
async def login(body: LoginReq, db: Client = Depends(get_db)):
    """账号/手机号 + 密码登录"""
    # 先按 account 查，再按 phone 查（两次查，避免依赖 or_ 过滤器）
    user = None
    r1 = _rows(db.table("users").select("*").eq("account", body.account).execute())
    if r1:
        user = r1[0]
    else:
        r2 = _rows(db.table("users").select("*").eq("phone", body.account).execute())
        if r2:
            user = r2[0]
    if not user:
        raise HTTPException(400, "账号不存在或密码不对")
    if not _check_password(body.password, user.get("password_hash") or ""):
        raise HTTPException(400, "账号不存在或密码不对")
    if user.get("is_guest"):
        # 游客账号不允许用密码登录
        raise HTTPException(400, "该账号是游客模式，请用游客入口")

    ttl = SESSION_TTL_DAYS if body.remember_30d else 1
    sess = _build_session(user["id"], db, ttl)
    user_after_rows = _rows(db.table("users").select("*").eq("id", user["id"]).execute())
    user_after = user_after_rows[0] if user_after_rows else user
    return AuthResp(
        user=_row_to_user(user_after),
        token=sess["token"],
        expires_at=sess["expires_at"],
        warn_renew=_need_warn(sess["expires_at"]),
    )


@router.post("/auth/guest", response_model=AuthResp)
async def guest_login(body: GuestReq, db: Client = Depends(get_db)):
    """游客模式：随机生成临时账号，不设密码"""
    guest_id = f"guest_{uuid.uuid4().hex[:8]}"
    insert_data = {
        "id": str(uuid.uuid4()),
        "account": guest_id,
        "nickname": body.nickname or f"游客_{uuid.uuid4().hex[:4]}",
        "avatar": "🎭",
        "is_guest": True,
        "login_ttl_days": GUEST_TTL_DAYS,
        "created_at": _iso(_now()),
    }
    res = db.table("users").insert(insert_data).execute()
    rows = _rows(res)
    if not rows:
        raise HTTPException(500, "游客账号创建失败")
    user = rows[0]
    sess = _build_session(user["id"], db, GUEST_TTL_DAYS)
    return AuthResp(
        user=_row_to_user(user),
        token=sess["token"],
        expires_at=sess["expires_at"],
        warn_renew=False,
    )


@router.post("/auth/sms/send", response_model=dict)
async def sms_send(body: SmsSendReq):
    """发送短信验证码（演示桩：固定返回 DEMO_SMS_CODE）"""
    code = DEMO_SMS_CODE  # 真实部署：从短信网关生成
    _SMS_STORE[body.phone] = {
        "code": code,
        "sent_at": _iso(_now()),
        "expire_at": _iso(_now() + timedelta(minutes=5)),
    }
    return {
        "ok": True,
        "msg": f"验证码已发送（演示模式，固定为 {code}，5 分钟内有效）",
        "demo_code": code,  # 演示模式直接返回；真实部署应删除此字段
    }


@router.post("/auth/sms/verify", response_model=AuthResp)
async def sms_verify(body: SmsVerifyReq, db: Client = Depends(get_db)):
    """短信验证码登录（手机号即账号）"""
    if body.code != DEMO_SMS_CODE:
        stored = _SMS_STORE.get(body.phone)
        if not stored or stored.get("code") != body.code:
            raise HTTPException(400, "验证码不对或已过期")
        if not _check_expiry(stored.get("expire_at")):
            raise HTTPException(400, "验证码已过期")
    # 查找/创建用户
    res = db.table("users").select("*").eq("phone", body.phone).execute()
    rows = _rows(res)
    if rows:
        user = rows[0]
        if user.get("is_guest"):
            raise HTTPException(400, "游客账号请走游客入口")
    else:
        # 自动注册
        nick = f"手机用户_{body.phone[-4:]}"
        ins = db.table("users").insert({
            "id": str(uuid.uuid4()),
            "account": f"phone_{body.phone}",
            "phone": body.phone,
            "nickname": nick,
            "avatar": "📱",
            "is_guest": False,
            "login_ttl_days": SESSION_TTL_DAYS,
            "created_at": _iso(_now()),
        }).execute()
        ins_rows = _rows(ins)
        if not ins_rows:
            raise HTTPException(500, "用户创建失败")
        user = ins_rows[0]
    sess = _build_session(user["id"], db, SESSION_TTL_DAYS)
    user_after = _rows(db.table("users").select("*").eq("id", user["id"]).execute())
    user_after = user_after[0] if user_after else user
    return AuthResp(
        user=_row_to_user(user_after),
        token=sess["token"],
        expires_at=sess["expires_at"],
        warn_renew=_need_warn(sess["expires_at"]),
    )


@router.post("/auth/wechat/qr", response_model=dict)
async def wechat_qr_create(db: Client = Depends(get_db)):
    """生成微信扫码登录 ticket（演示桩：返回一个假的 ticket + 假 openid）"""
    ticket = secrets.token_urlsafe(16)
    fake_openid = f"{DEMO_WECHAT_OPENID_PREFIX}{secrets.token_hex(4)}"
    _WX_QR_STORE[ticket] = {
        "openid": fake_openid,
        "scanned": False,
        "created_at": _iso(_now()),
        "expire_at": _iso(_now() + timedelta(minutes=2)),
    }
    return {
        "ticket": ticket,
        "qr_payload": f"wechat://scan?ticket={ticket}",  # 前端用任意二维码库渲染
        "expire_at": _WX_QR_STORE[ticket]["expire_at"],
        "demo_tip": "演示模式：用 /auth/wechat/callback 模拟扫码确认（生产需微信开放平台 OAuth 回调）",
    }


@router.post("/auth/wechat/callback", response_model=AuthResp)
async def wechat_callback(body: WechatCallbackReq, db: Client = Depends(get_db)):
    """演示桩：模拟用户'扫码并确认'，等价于拿到 openid 后登录/注册"""
    info = _WX_QR_STORE.get(body.ticket)
    if not info:
        raise HTTPException(400, "二维码已失效，请刷新")
    if not _check_expiry(info.get("expire_at")):
        raise HTTPException(400, "二维码已过期")
    openid = body.openid or info["openid"]
    # 查找或创建用户
    res = db.table("users").select("*").eq("wechat_openid", openid).execute()
    rows = _rows(res)
    if rows:
        user = rows[0]
    else:
        ins = db.table("users").insert({
            "id": str(uuid.uuid4()),
            "account": f"wx_{openid[-8:]}",
            "wechat_openid": openid,
            "nickname": f"微信用户_{openid[-4:]}",
            "avatar": "💚",
            "is_guest": False,
            "login_ttl_days": SESSION_TTL_DAYS,
            "created_at": _iso(_now()),
        }).execute()
        ins_rows = _rows(ins)
        if not ins_rows:
            raise HTTPException(500, "微信用户创建失败")
        user = ins_rows[0]
    sess = _build_session(user["id"], db, SESSION_TTL_DAYS)
    # 用完后作废 ticket
    _WX_QR_STORE.pop(body.ticket, None)
    user_after = _rows(db.table("users").select("*").eq("id", user["id"]).execute())
    user_after = user_after[0] if user_after else user
    return AuthResp(
        user=_row_to_user(user_after),
        token=sess["token"],
        expires_at=sess["expires_at"],
        warn_renew=False,
    )


@router.post("/auth/logout", response_model=dict)
async def logout(user: Dict[str, Any] = Depends(require_user), db: Client = Depends(get_db)):
    """注销：清掉 session_token"""
    db.table("users").update({
        "session_token": None,
        "session_expires_at": None,
    }).eq("id", user["id"]).execute()
    return {"ok": True}


@router.post("/auth/renew", response_model=AuthResp)
async def renew_session(user: Dict[str, Any] = Depends(require_user), db: Client = Depends(get_db)):
    """续期：重新设置 30 天"""
    ttl = int(user.get("login_ttl_days") or SESSION_TTL_DAYS)
    sess = _build_session(user["id"], db, ttl)
    user_after = _rows(db.table("users").select("*").eq("id", user["id"]).execute())
    user_after = user_after[0] if user_after else user
    return AuthResp(
        user=_row_to_user(user_after),
        token=sess["token"],
        expires_at=sess["expires_at"],
        warn_renew=False,
    )


@router.get("/auth/me", response_model=UserOut)
async def me(user: Dict[str, Any] = Depends(require_user)):
    return _row_to_user(user)


@router.get("/auth/check", response_model=dict)
async def check_session(user: Optional[Dict[str, Any]] = Depends(_current_user)):
    """轻量检查：返回是否登录 + 距过期天数（前端用于决定是否弹续期）"""
    if not user:
        return {"logged_in": False}
    exp = user.get("session_expires_at")
    days_left = None
    if exp:
        try:
            s = exp.replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            days_left = (dt - _now()).days
        except Exception:
            pass
    return {
        "logged_in": True,
        "user_id": user["id"],
        "is_guest": bool(user.get("is_guest")),
        "days_left": days_left,
        "warn_renew": _need_warn(exp),
    }
