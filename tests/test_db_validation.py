import pytest
from app.database import get_db


class TestDBDataIntegrity:
    """数据库数据完整性校验 — 通过 API 操作后直接查数据库验证"""

    @pytest.mark.db
    def test_product_create_persisted(self, client, admin_headers):
        """API 创建商品后，数据库中有对应的行且字段值一致"""
        resp = client.post("/api/products", json={
            "name": "DB 校验商品", "price": 88.88, "stock": 50, "category": "图书",
        }, headers=admin_headers)
        pid = resp.json()["id"]

        conn = get_db()
        row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
        conn.close()

        assert row is not None
        assert row["name"] == "DB 校验商品"
        assert row["price"] == 88.88
        assert row["stock"] == 50

    @pytest.mark.db
    def test_product_delete_removed_from_db(self, client, admin_headers):
        """API 删除商品后，数据库记录已移除"""
        create_resp = client.post("/api/products", json={
            "name": "即将删除", "price": 1.00,
        }, headers=admin_headers)
        pid = create_resp.json()["id"]

        client.delete(f"/api/products/{pid}", headers=admin_headers)

        conn = get_db()
        row = conn.execute("SELECT id FROM products WHERE id = ?", (pid,)).fetchone()
        conn.close()
        assert row is None

    @pytest.mark.db
    def test_user_create_persisted(self, client, admin_headers):
        """创建用户后数据库校验 — 密码存储为哈希而非明文"""
        resp = client.post("/api/users", json={
            "username": "dbcheck_user", "password": "secret123",
        }, headers=admin_headers)
        uid = resp.json()["id"]

        conn = get_db()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        conn.close()

        assert row["username"] == "dbcheck_user"
        assert row["password_hash"] != "secret123"  # 不是明文
        assert len(row["password_hash"]) > 20  # bcrypt 哈希足够长

    @pytest.mark.db
    def test_update_price_in_db(self, client, admin_headers):
        """修改价格后数据库确认旧值消失"""
        client.put("/api/products/1", json={"price": 666.66}, headers=admin_headers)

        conn = get_db()
        row = conn.execute("SELECT price FROM products WHERE id = 1").fetchone()
        conn.close()
        assert row["price"] == 666.66

    @pytest.mark.db
    def test_unique_username_constraint(self, client, admin_headers):
        """用户名唯一约束：尝试插入重复 username 应该失败"""
        conn = get_db()
        conn.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                      ("unique_test", "hash1", "user"))
        conn.commit()
        # 同样 username 再插一次，应抛出 IntegrityError
        with pytest.raises(Exception):
            conn.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                         ("unique_test", "hash2", "user"))
            conn.commit()
        conn.close()

    @pytest.mark.db
    def test_stock_non_negative_constraint(self, client, admin_headers):
        """库存 CHECK 约束：负数库存应被拒绝"""
        conn = get_db()
        with pytest.raises(Exception):
            conn.execute(
                "INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
                ("违规商品", 10.00, -1),
            )
            conn.commit()
        conn.close()

    @pytest.mark.db
    def test_price_non_negative_constraint(self, client, admin_headers):
        """价格 CHECK 约束：负数价格应被拒绝"""
        conn = get_db()
        with pytest.raises(Exception):
            conn.execute(
                "INSERT INTO products (name, price) VALUES (?, ?)",
                ("违规商品", -5.00),
            )
            conn.commit()
        conn.close()

    @pytest.mark.db
    @pytest.mark.smoke
    def test_multi_table_consistency(self, client, admin_headers):
        """多表关联一致性：创建商品后通过多表交叉查询确认数据正确"""
        # 创建商品
        create_resp = client.post("/api/products", json={
            "name": "跨表校验商品", "price": 1299.00, "category": "电子产品",
        }, headers=admin_headers)
        pid = create_resp.json()["id"]

        # 多表联查：商品 + 同一个创建者的用户信息
        conn = get_db()
        row = conn.execute("""
            SELECT p.name, p.price, p.category, u.username
            FROM products p, users u
            WHERE p.id = ? AND u.id = 1
        """, (pid,)).fetchone()
        conn.close()

        assert row["name"] == "跨表校验商品"
        assert row["price"] == 1299.00
        assert row["username"] == "admin"
