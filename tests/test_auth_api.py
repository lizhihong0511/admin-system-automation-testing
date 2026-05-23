import pytest


class TestAuthLogin:
    """认证登录接口测试"""

    @pytest.mark.api
    def test_login_success_admin(self, client):
        """管理员正常登录，返回 token + 用户信息"""
        resp = client.post("/api/auth/login", json={
            "username": "admin", "password": "admin123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert data["username"] == "admin"
        assert data["role"] == "admin"

    @pytest.mark.api
    def test_login_success_user(self, client):
        """普通用户正常登录"""
        resp = client.post("/api/auth/login", json={
            "username": "testuser", "password": "test123",
        })
        assert resp.status_code == 200
        assert resp.json()["role"] == "user"

    @pytest.mark.api
    def test_login_wrong_password(self, client):
        """密码错误返回 401"""
        resp = client.post("/api/auth/login", json={
            "username": "admin", "password": "wrongpassword",
        })
        assert resp.status_code == 401
        assert "用户名或密码错误" in resp.json()["detail"]

    @pytest.mark.api
    def test_login_nonexistent_user(self, client):
        """不存在的用户返回 401"""
        resp = client.post("/api/auth/login", json={
            "username": "ghost", "password": "123456",
        })
        assert resp.status_code == 401

    @pytest.mark.api
    def test_login_empty_username(self, client):
        """用户名为空触发 Pydantic 校验 → 422"""
        resp = client.post("/api/auth/login", json={
            "username": "", "password": "123456",
        })
        assert resp.status_code == 422

    @pytest.mark.api
    def test_login_empty_password(self, client):
        """密码为空触发 Pydantic 校验 → 422"""
        resp = client.post("/api/auth/login", json={
            "username": "admin", "password": "",
        })
        assert resp.status_code == 422

    @pytest.mark.api
    def test_login_missing_field(self, client):
        """缺少必填字段返回 422"""
        resp = client.post("/api/auth/login", json={"username": "admin"})
        assert resp.status_code == 422

    @pytest.mark.smoke
    @pytest.mark.api
    def test_login_then_access_protected(self, client, admin_token):
        """登录后可以访问受保护接口"""
        resp = client.get("/api/auth/me", cookies={"token": admin_token})
        assert resp.status_code == 200
        assert resp.json()["role"] == "admin"


class TestAuthMe:
    """获取当前用户信息接口"""

    @pytest.mark.api
    def test_me_with_valid_token(self, client, admin_headers):
        resp = client.get("/api/auth/me", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["username"] == "admin"

    @pytest.mark.api
    def test_me_without_token(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    @pytest.mark.api
    def test_me_with_invalid_token(self, client):
        resp = client.get("/api/auth/me", cookies={"token": "invalid-token-here"})
        assert resp.status_code == 401
