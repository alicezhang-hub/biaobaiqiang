"""
Supabase 客户端（基于 subprocess + curl.exe）
不依赖 supabase-py 库，规避当前 Python 3.14 ssl 兼容问题。

提供与 supabase-py 兼容的链式 API：
    db.table("users").select("*").eq("id", x).execute()
    db.table("users").insert({...}).execute()
    db.table("users").update({...}).eq("id", x).execute()
    db.table("users").delete().eq("id", x).execute()
返回的 Response 含 .data (List) 和 .count (Optional[int])
"""

import os
import json
import tempfile
import subprocess
import urllib.parse
from typing import Any, Dict, List, Optional


# ---------- .env 加载（避免 dotenv 依赖） ----------
def _load_env():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


_load_env()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")


# ---------- Response ----------
class _Response:
    def __init__(self, data, count=None):
        self.data = data
        self.count = count


# ---------- Table 链式 ----------
class _Table:
    def __init__(self, client, name):
        self._c = client
        self._name = name
        self._method = "GET"
        self._body: Any = None
        self._select_cols = "*"
        self._filters: List[tuple] = []   # (col, op, val)
        self._order: Optional[str] = None
        self._limit: Optional[int] = None
        self._count_exact: bool = False

    # ----- 动词 -----
    def select(self, columns: str = "*", count: Optional[str] = None):
        self._method = "GET"
        self._select_cols = columns
        if count == "exact":
            self._count_exact = True
        return self

    def insert(self, data):
        self._method = "POST"
        self._body = data
        return self

    def update(self, data):
        self._method = "PATCH"
        self._body = data
        return self

    def upsert(self, data, on_conflict: Optional[str] = None):
        # PostgREST upsert: POST + Prefer: resolution=merge-duplicates
        self._method = "POST"
        self._body = data
        self._upsert = on_conflict
        return self

    def delete(self):
        self._method = "DELETE"
        return self

    # ----- 过滤 -----
    def eq(self, col, val):   self._filters.append((col, "eq", val));   return self
    def neq(self, col, val):  self._filters.append((col, "neq", val));  return self
    def gt(self, col, val):   self._filters.append((col, "gt", val));   return self
    def gte(self, col, val):  self._filters.append((col, "gte", val));  return self
    def lt(self, col, val):   self._filters.append((col, "lt", val));   return self
    def lte(self, col, val):  self._filters.append((col, "lte", val));  return self
    def like(self, col, val): self._filters.append((col, "like", val)); return self
    def ilike(self, col, val):self._filters.append((col, "ilike", val));return self
    def in_(self, col, vals):
        # PostgREST: id=in.(v1,v2,v3) — 元素不加引号
        if isinstance(vals, (list, tuple)):
            joined = ",".join(str(v) for v in vals)
        else:
            joined = str(vals)
        self._filters.append((col, "in", f"({joined})"))
        return self
    def is_(self, col, val):  self._filters.append((col, "is", val));   return self
    def contains(self, col, val):
        # jsonb contains: 用 cs.{json}
        self._filters.append((col, "cs", json.dumps(val, ensure_ascii=False)))
        return self

    # ----- 排序 / 分页 -----
    def order(self, col, desc: bool = False):
        self._order = f"{col}.{'desc' if desc else 'asc'}"
        return self

    def limit(self, n):
        self._limit = n
        return self

    def range(self, a, b):
        self._range = (a, b)
        return self

    # ----- 执行 -----
    def execute(self) -> _Response:
        # 拼 query string
        params: List[tuple] = []
        if self._method == "GET":
            params.append(("select", self._select_cols))
        for col, op, val in self._filters:
            if isinstance(val, bool):
                val_s = "true" if val else "false"
            elif val is None:
                val_s = "null"
            else:
                val_s = str(val)
            params.append((col, f"{op}.{val_s}"))
        if self._order:
            params.append(("order", self._order))
        if self._limit is not None:
            params.append(("limit", str(self._limit)))
        if hasattr(self, "_range") and self._range:
            params.append(("offset", str(self._range[0])))
            params.append(("limit", str(self._range[1] - self._range[0] + 1)))

        qs = urllib.parse.urlencode(params, safe=".,()")
        url = f"{self._c.base}/{self._name}?{qs}" if qs else f"{self._c.base}/{self._name}"

        # 拼 curl 命令
        cmd = ["curl.exe", "-s", "-m", "30", "-X", self._method, url]
        for k, v in self._c.headers.items():
            cmd.extend(["-H", f"{k}: {v}"])
        if self._count_exact and self._method == "GET":
            cmd.extend(["-H", "Prefer: count=exact"])
        elif self._method == "POST":
            cmd.extend(["-H", "Prefer: return=representation"])
        if hasattr(self, "_upsert") and self._method == "POST":
            oc = self._upsert or ""
            cmd[-1] = f"Prefer: resolution=merge-duplicates"
            if oc:
                params_on_conflict = [("on_conflict", oc)]
                # 把 on_conflict 接到 query string
                sep = "&" if "?" in url else "?"
                extra = urllib.parse.urlencode(params_on_conflict, safe=",")
                url = url + sep + extra
                cmd[cmd.index(self._method) + 1] = self._method  # noop
                # rewrite url
                idx = cmd.index(self._method) + 1
                cmd[idx] = url

        body_file = None
        if self._method in ("POST", "PATCH", "PUT") and self._body is not None:
            body_str = json.dumps(self._body, ensure_ascii=False)
            tf = tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", delete=False, suffix=".json"
            )
            tf.write(body_str)
            tf.close()
            body_file = tf.name
            cmd.extend(["-H", "Content-Type: application/json", "--data-binary", f"@{body_file}"])

        try:
            r = subprocess.run(
                cmd,
                capture_output=True,
                timeout=60,
            )
            if r.returncode != 0:
                err = r.stderr.decode("utf-8", errors="replace") if r.stderr else ""
                raise RuntimeError(
                    f"curl failed (code {r.returncode}): {err[:500]}"
                )
            stdout_bytes = r.stdout or b""
            text = stdout_bytes.decode("utf-8", errors="replace")
            if not text.strip():
                data: Any = []
            else:
                try:
                    data = json.loads(text)
                except json.JSONDecodeError:
                    data = text
            return _Response(data, count=None)
        finally:
            if body_file and os.path.exists(body_file):
                try:
                    os.unlink(body_file)
                except OSError:
                    pass


# ---------- Client ----------
class Client:
    def __init__(self, url: str, key: str):
        self.base = f"{url}/rest/v1"
        self.headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    def table(self, name: str) -> _Table:
        return _Table(self, name)


# ---------- 工厂 ----------
def get_db() -> Client:
    """FastAPI 依赖：每次请求都返回新 Client（轻量，curl 每次新建连接）"""
    return Client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def _build_client() -> Client:
    """脚本用：单次构造"""
    return Client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
