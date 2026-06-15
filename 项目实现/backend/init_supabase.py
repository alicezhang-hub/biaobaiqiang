"""
把 demo_data.py 中的种子数据一次性灌入 Supabase。
执行：python init_supabase.py
"""

import sys
import os
import uuid
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))

from database import _build_client  # noqa: E402  (database.py 内部已加载 .env)
from demo_data import SAMPLE_USERS, SAMPLE_POSTS  # noqa: E402


def _now_iso():
    return datetime.now().isoformat()


def main():
    db = _build_client()
    print("[INFO] Connected to Supabase")

    # 1) 清空演示数据（保留 schema）
    print("[INFO] Cleaning existing demo data...")
    db.table("likes").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    db.table("messages").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    db.table("posts").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    db.table("users").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()

    # 2) demo_user
    print("[INFO] Inserting demo_user...")
    db.table("users").insert({
        "id": "demo_user",
        "nickname": "我（当前用户）",
        "avatar": "😊",
        "gender": 1,
        "college": "信息学院",
        "grade": "大三",
        "created_at": _now_iso(),
    }).execute()

    # 3) 示例用户
    print(f"[INFO] Inserting {len(SAMPLE_USERS)} sample users...")
    for u in SAMPLE_USERS:
        db.table("users").insert({
            "id": u.get("id") or str(uuid.uuid4()),
            "openid": u.get("openid"),
            "nickname": u.get("nickname"),
            "avatar": u.get("avatar", "/default-avatar.png"),
            "gender": u.get("gender", 0),
            "bio": u.get("bio"),
            "college": u.get("college"),
            "grade": u.get("grade"),
            "created_at": _now_iso(),
        }).execute()

    # 4) 帖子
    print(f"[INFO] Inserting {len(SAMPLE_POSTS)} posts...")
    for i, p in enumerate(SAMPLE_POSTS):
        db.table("posts").insert({
            "id": str(uuid.uuid4()),
            "author_id": p.get("author_id"),
            "content": p.get("content"),
            "type": p.get("type"),
            "tags": p.get("tags", []),
            "media_urls": p.get("media_urls", []),
            "is_anonymous": p.get("is_anonymous", False),
            "like_count": p.get("like_count", 0),
            "comments": p.get("comments", []),
            "status": 1,
            "created_at": p.get("created_at") or f"2026-06-01T{8 + i % 12}:00:00",
        }).execute()

    # 5) 统计
    users = db.table("users").select("id").execute()
    posts = db.table("posts").select("id").execute()
    print(f"\n[STATS]")
    print(f"   - Users: {len(users.data or [])}")
    print(f"   - Posts: {len(posts.data or [])}")
    print("\n[SUCCESS] Demo data loaded into Supabase!")


if __name__ == "__main__":
    main()
