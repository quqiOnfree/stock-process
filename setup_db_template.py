"""一次性脚本：创建 stock_db 数据库（如果不存在）。"""
import psycopg

conn = psycopg.connect(
    host="localhost", port=5432, dbname="postgres",
    user="postgres", password="Qqof.top@2024",
    connect_timeout=10, autocommit=True,
)
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = 'stock_db'")
if cur.fetchone():
    print("stock_db already exists, skipping.")
else:
    cur.execute("CREATE DATABASE stock_db")
    print("stock_db created!")
conn.close()
