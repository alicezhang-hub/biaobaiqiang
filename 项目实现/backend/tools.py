"""
工具调用层（适配 Supabase）
把 database_query/insert/update/delete 改成 PostgREST 调用。
"""

from typing import Dict, Any
from supabase import Client


class ToolRouter:
    """工具路由 - 工厂模式分发"""

    def __init__(self, db: Client):
        self.db = db
        self.tools = {
            "database_query": self._database_query,
            "database_insert": self._database_insert,
            "database_update": self._database_update,
            "database_delete": self._database_delete,
        }

    async def execute(self, tool_call: Dict[str, Any]) -> Dict[str, Any]:
        tool_name = tool_call.get("tool")
        params = tool_call.get("params", {})
        if tool_name in self.tools:
            return await self.tools[tool_name](params)
        return {"status": "error", "message": f"Unknown tool: {tool_name}"}

    # ---------------- query ----------------
    async def _database_query(self, params: Dict) -> Dict[str, Any]:
        table = params.get("table")
        conditions = params.get("conditions", {})
        order_by = params.get("order_by")
        limit = int(params.get("limit", 20))
        offset = int(params.get("offset", 0))

        try:
            q = self.db.table(table).select("*")
            q = self._apply_filters(q, conditions, table)
            q = self._apply_order(q, order_by)
            q = q.range(offset, offset + limit - 1)
            res = q.execute()
            rows = res.data or []

            if table == "posts":
                rows = self._attach_authors(rows)

            return {
                "status": "success",
                "row_count": len(rows),
                "rows": rows,
                "total": len(rows),
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ---------------- insert ----------------
    async def _database_insert(self, params: Dict) -> Dict[str, Any]:
        table = params.get("table")
        data = params.get("data", {})
        try:
            res = self.db.table(table).insert(data).execute()
            row = (res.data or [data])[0]
            return {"status": "success", "id": row.get("id"), "data": row}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ---------------- update ----------------
    async def _database_update(self, params: Dict) -> Dict[str, Any]:
        table = params.get("table")
        conditions = params.get("conditions", {})
        data = params.get("data", {})
        try:
            q = self.db.table(table).update(data)
            q = self._apply_filters(q, conditions, table)
            res = q.execute()
            return {"status": "success", "updated": len(res.data or [])}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ---------------- delete ----------------
    async def _database_delete(self, params: Dict) -> Dict[str, Any]:
        table = params.get("table")
        conditions = params.get("conditions", {})
        try:
            q = self.db.table(table).delete()
            q = self._apply_filters(q, conditions, table)
            res = q.execute()
            return {"status": "success", "deleted": len(res.data or [])}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ---------------- helpers ----------------
    def _apply_filters(self, q, conditions: Dict[str, Any], table: str):
        if "type" in conditions:
            q = q.eq("type", conditions["type"])
        if "status" in conditions:
            q = q.eq("status", conditions["status"])
        if "id" in conditions:
            q = q.eq("id", conditions["id"])
        if "user_id" in conditions:
            q = q.eq("user_id", conditions["user_id"])
        if "post_id" in conditions:
            q = q.eq("post_id", conditions["post_id"])
        if "content_like" in conditions:
            q = q.ilike("content", f"%{conditions['content_like']}%")
        # posts 默认只看已审核
        if table == "posts" and "status" not in conditions:
            q = q.eq("status", 1)
        return q

    def _apply_order(self, q, order_by):
        if not order_by:
            return q.order("created_at", desc=True)
        if order_by.get("field") == "created_at":
            return q.order("created_at", desc=(order_by.get("direction") == "DESC"))
        return q

    def _attach_authors(self, rows):
        ids = list({r.get("author_id") for r in rows if r.get("author_id")})
        if not ids:
            for r in rows:
                r["author"] = {"id": None, "nickname": "匿名", "avatar": "/default-avatar.png"}
            return rows
        try:
            res = self.db.table("users").select("id,nickname,avatar").in_("id", ids).execute()
            users = {u["id"]: u for u in (res.data or [])}
        except Exception:
            users = {}
        for r in rows:
            a = users.get(r.get("author_id"))
            r["author"] = {
                "id": a["id"] if a else None,
                "nickname": a["nickname"] if a else "匿名",
                "avatar": a["avatar"] if a else "/default-avatar.png",
            }
        return rows
