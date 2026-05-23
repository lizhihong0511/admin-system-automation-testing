import pytest


class TestProductList:
    """GET /api/products — 商品列表（所有登录用户可访问）"""

    @pytest.mark.api
    def test_list_all_products(self, client, user_headers):
        """返回所有商品，初始化数据有 7 条"""
        resp = client.get("/api/products", headers=user_headers)
        assert resp.status_code == 200
        products = resp.json()
        assert isinstance(products, list)
        assert len(products) >= 7

    @pytest.mark.api
    def test_search_by_name(self, client, user_headers):
        """按名称搜索"""
        resp = client.get("/api/products?search=iPhone", headers=user_headers)
        assert resp.status_code == 200
        products = resp.json()
        assert len(products) >= 1
        assert any("iPhone" in p["name"] for p in products)

    @pytest.mark.api
    def test_search_no_match(self, client, user_headers):
        """搜索不存在的关键词返回空列表"""
        resp = client.get("/api/products?search=NOTEXIST999", headers=user_headers)
        assert resp.status_code == 200
        assert resp.json() == []

    @pytest.mark.api
    def test_filter_by_category(self, client, user_headers):
        """按分类筛选"""
        resp = client.get("/api/products?category=图书", headers=user_headers)
        assert resp.status_code == 200
        products = resp.json()
        assert len(products) >= 2
        for p in products:
            assert p["category"] == "图书"

    @pytest.mark.api
    def test_combine_search_and_filter(self, client, user_headers):
        """搜索 + 分类组合查询"""
        resp = client.get("/api/products?search=Python&category=图书", headers=user_headers)
        assert resp.status_code == 200
        products = resp.json()
        assert len(products) >= 1
        assert products[0]["category"] == "图书"


class TestProductDetail:
    """GET /api/products/{id} — 商品详情"""

    @pytest.mark.api
    def test_detail_existing(self, client, user_headers):
        resp = client.get("/api/products/1", headers=user_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == 1
        assert "name" in resp.json()
        assert "price" in resp.json()

    @pytest.mark.api
    def test_detail_nonexistent(self, client, user_headers):
        resp = client.get("/api/products/9999", headers=user_headers)
        assert resp.status_code == 404


class TestProductCreate:
    """POST /api/products — 创建商品（admin only）"""

    @pytest.mark.api
    def test_create_success(self, client, admin_headers):
        resp = client.post("/api/products", json={
            "name": "测试新增商品",
            "category": "图书",
            "price": 59.00,
            "stock": 100,
            "status": "on",
            "description": "自动化测试创建",
        }, headers=admin_headers)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "测试新增商品"
        assert data["price"] == 59.00
        assert data["id"] is not None

    @pytest.mark.api
    @pytest.mark.smoke
    def test_create_with_defaults(self, client, admin_headers):
        """仅传必填字段，验证默认值"""
        resp = client.post("/api/products", json={
            "name": "最简商品",
            "price": 1.00,
        }, headers=admin_headers)
        assert resp.status_code == 201
        data = resp.json()
        assert data["stock"] == 0
        assert data["status"] == "on"
        assert data["category"] == ""

    @pytest.mark.api
    def test_create_as_regular_user(self, client, user_headers):
        """普通用户不能创建商品"""
        resp = client.post("/api/products", json={
            "name": "非法创建", "price": 1.00,
        }, headers=user_headers)
        assert resp.status_code == 403

    @pytest.mark.api
    def test_create_negative_price(self, client, admin_headers):
        """价格 ≤ 0 → 422"""
        resp = client.post("/api/products", json={
            "name": "负价格", "price": -10.00,
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_zero_price(self, client, admin_headers):
        """价格为 0 → 422"""
        resp = client.post("/api/products", json={
            "name": "零价格", "price": 0,
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_negative_stock(self, client, admin_headers):
        """库存为负数 → 422"""
        resp = client.post("/api/products", json={
            "name": "负库存", "price": 10.00, "stock": -5,
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_invalid_status(self, client, admin_headers):
        """非法状态 → 422"""
        resp = client.post("/api/products", json={
            "name": "坏状态", "price": 10.00, "status": "deleted",
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_empty_name(self, client, admin_headers):
        """空名称 → 422"""
        resp = client.post("/api/products", json={
            "name": "", "price": 10.00,
        }, headers=admin_headers)
        assert resp.status_code == 422


class TestProductUpdate:
    """PUT /api/products/{id} — 更新商品"""

    @pytest.mark.api
    def test_update_price_and_stock(self, client, admin_headers):
        resp = client.put("/api/products/1", json={
            "price": 9999.00, "stock": 999,
        }, headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["price"] == 9999.00
        assert data["stock"] == 999

    @pytest.mark.api
    def test_update_status_to_off(self, client, admin_headers):
        """下架商品"""
        resp = client.put("/api/products/1", json={"status": "off"}, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "off"

    @pytest.mark.api
    def test_update_nonexistent(self, client, admin_headers):
        resp = client.put("/api/products/9999", json={"price": 1.00}, headers=admin_headers)
        assert resp.status_code == 404

    @pytest.mark.api
    def test_update_as_user(self, client, user_headers):
        resp = client.put("/api/products/1", json={"price": 1.00}, headers=user_headers)
        assert resp.status_code == 403


class TestProductDelete:
    """DELETE /api/products/{id} — 删除商品"""

    @pytest.mark.api
    def test_delete_success(self, client, admin_headers):
        # 先创建一个临时商品
        create_resp = client.post("/api/products", json={
            "name": "待删除", "price": 1.00,
        }, headers=admin_headers)
        pid = create_resp.json()["id"]

        resp = client.delete(f"/api/products/{pid}", headers=admin_headers)
        assert resp.status_code == 200
        assert "删除成功" in resp.json()["detail"]

        # 确认真的删了
        get_resp = client.get(f"/api/products/{pid}", headers=admin_headers)
        assert get_resp.status_code == 404

    @pytest.mark.api
    def test_delete_nonexistent(self, client, admin_headers):
        resp = client.delete("/api/products/9999", headers=admin_headers)
        assert resp.status_code == 404

    @pytest.mark.api
    def test_delete_as_user(self, client, user_headers):
        resp = client.delete("/api/products/1", headers=user_headers)
        assert resp.status_code == 403
