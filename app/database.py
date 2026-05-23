import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "app.db")


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_transaction():
    conn = get_db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            email TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL CHECK(price >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            status TEXT NOT NULL DEFAULT 'on',
            description TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    conn.close()


def seed_db():
    """初始化种子数据：admin 账号 + 示例商品。幂等，重复执行不会重复插入。"""
    from app.auth import hash_password

    conn = get_db()

    existing = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, email) VALUES (?, ?, ?, ?)",
            ("admin", hash_password("admin123"), "admin", "admin@example.com"),
        )
        conn.execute(
            "INSERT INTO users (username, password_hash, role, email) VALUES (?, ?, ?, ?)",
            ("testuser", hash_password("test123"), "user", "user@example.com"),
        )

    products = conn.execute("SELECT COUNT(*) as cnt FROM products").fetchone()
    if products["cnt"] == 0:
        items = [
            ("iPhone 15 Pro", "电子产品", 8999.00, 150, "on", "Apple 旗舰手机"),
            ("MacBook Air M3", "电子产品", 10999.00, 80, "on", "轻薄笔记本"),
            ("机械键盘 K8", "外设", 499.00, 300, "on", "87键 青轴"),
            ("Python 编程入门", "图书", 69.00, 500, "on", "零基础学 Python"),
            ("测试驱动开发", "图书", 89.00, 200, "on", "TDD 实战指南"),
            ("无线鼠标", "外设", 129.00, 0, "on", "静音办公鼠标"),
            ("已下架商品", "其他", 99.00, 10, "off", "状态为下架的测试数据"),
        ]
        conn.executemany(
            "INSERT INTO products (name, category, price, stock, status, description) VALUES (?, ?, ?, ?, ?, ?)",
            items,
        )

    conn.commit()
    conn.close()
