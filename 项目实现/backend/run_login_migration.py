"""执行 sql/migration_login.sql 中的 SQL 语句
走 supabase 控制台 SQL editor 通常最方便；这里尝试用 anon key 跑 RPC，不行就给提示
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))

from database import _build_client

def main():
    db = _build_client()
    sql_path = os.path.join(os.path.dirname(__file__), "sql", "migration_login.sql")
    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()
    print("=" * 60)
    print("请把以下 SQL 复制到 Supabase 控制台 > SQL Editor 中执行：")
    print("=" * 60)
    print(sql)
    print("=" * 60)
    print("执行后，会给 users 表加上 10 个字段和 4 个索引。")
    print("如果表里已经有这些字段（IF NOT EXISTS 兼容），不会报错。")

if __name__ == "__main__":
    main()
