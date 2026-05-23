import pytest


class TestUserList:
    """GET /api/users — 用户列表"""

    @pytest.mark.api
    def test_list_as_admin(self, client, admin_headers):
        """管理员可以查看用户列表"""
        resp = client.get("/api/users", headers=admin_headers)
        assert resp.status_code == 200
        users = resp.json()
        assert isinstance(users, list)
        assert len(users) >= 2
        usernames = [u["username"] for u in users]
        assert "admin" in usernames
        assert "testuser" in usernames

    @pytest.mark.api
    def test_list_as_regular_user_denied(self, client, user_headers):
        """普通用户无权查看用户列表"""
        resp = client.get("/api/users", headers=user_headers)
        assert resp.status_code == 403

    @pytest.mark.api
    def test_list_without_token(self, client):
        """未登录无法查看"""
        resp = client.get("/api/users")
        assert resp.status_code == 401


class TestUserCreate:
    """POST /api/users — 创建用户"""

    @pytest.mark.api
    def test_create_user_success(self, client, admin_headers):
        """管理员创建用户成功"""
        resp = client.post("/api/users", json={
            "username": "newuser",
            "password": "newpass123",
            "role": "user",
            "email": "new@test.com",
        }, headers=admin_headers)
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "newuser"
        assert data["role"] == "user"
        assert "password_hash" not in data  # 密码哈希不暴露

    @pytest.mark.api
    def test_create_user_with_default_role(self, client, admin_headers):
        """不传 role 时默认创建普通用户"""
        resp = client.post("/api/users", json={
            "username": "defaultrole",
            "password": "pass123456",
        }, headers=admin_headers)
        assert resp.status_code == 201
        assert resp.json()["role"] == "user"

    @pytest.mark.api
    def test_create_duplicate_username(self, client, admin_headers):
        """重复用户名返回 409"""
        client.post("/api/users", json={
            "username": "dupuser", "password": "pass123456",
        }, headers=admin_headers)
        resp = client.post("/api/users", json={
            "username": "dupuser", "password": "another456",
        }, headers=admin_headers)
        assert resp.status_code == 409

    @pytest.mark.api
    def test_create_as_regular_user(self, client, user_headers):
        """普通用户无权创建"""
        resp = client.post("/api/users", json={
            "username": "hacker", "password": "hack123456",
        }, headers=user_headers)
        assert resp.status_code == 403

    @pytest.mark.api
    def test_create_short_password(self, client, admin_headers):
        """密码过短 → 422"""
        resp = client.post("/api/users", json={
            "username": "shortpw", "password": "12345",
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_invalid_role(self, client, admin_headers):
        """非法角色 → 422"""
        resp = client.post("/api/users", json={
            "username": "badrole", "password": "pass123456", "role": "superadmin",
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_empty_username(self, client, admin_headers):
        """空用户名 → 422"""
        resp = client.post("/api/users", json={
            "username": "", "password": "pass123456",
        }, headers=admin_headers)
        assert resp.status_code == 422

    @pytest.mark.api
    def test_create_unauthenticated(self, client):
        """未登录无法创建用户"""
        resp = client.post("/api/users", json={
            "username": "nologin", "password": "pass123456",
        })
        assert resp.status_code == 401


class TestUserUpdate:
    """PUT /api/users/{id} — 更新用户"""

    @pytest.mark.api
    def test_update_email(self, client, admin_headers):
        """更新用户邮箱"""
        resp = client.put("/api/users/2", json={"email": "updated@test.com"}, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["email"] == "updated@test.com"

    @pytest.mark.api
    def test_update_nonexistent(self, client, admin_headers):
        """更新不存在的用户 → 404"""
        resp = client.put("/api/users/999", json={"email": "x@x.com"}, headers=admin_headers)
        assert resp.status_code == 404

    @pytest.mark.api
    def test_update_as_regular_user(self, client, user_headers):
        """普通用户不能更新他人"""
        resp = client.put("/api/users/1", json={"email": "hacked@x.com"}, headers=user_headers)
        assert resp.status_code == 403

class TestUserDelete:
    """DELETE /api/users/{id} — 删除用户"""

    @pytest.mark.api
    def test_delete_user(self, client, admin_headers):
        """管理员删除用户"""
        # 先创建一个待删除的用户
        create_resp = client.post("/api/users", json={
            "username": "to_delete", "password": "pass123456",
        }, headers=admin_headers)
        uid = create_resp.json()["id"]

        resp = client.delete(f"/api/users/{uid}", headers=admin_headers)
        assert resp.status_code == 200
        assert "删除成功" in resp.json()["detail"]

        # 确认已删除
        list_resp = client.get("/api/users", headers=admin_headers)
        assert "to_delete" not in [u["username"] for u in list_resp.json()]

    @pytest.mark.api
    def test_delete_self(self, client, admin_headers):
        """不能删除自己"""
        resp = client.delete("/api/users/1", headers=admin_headers)
        assert resp.status_code == 400

    @pytest.mark.api
    def test_delete_nonexistent(self, client, admin_headers):
        """删除不存在的用户 → 404"""
        resp = client.delete("/api/users/999", headers=admin_headers)
        assert resp.status_code == 404

    @pytest.mark.api
    def test_delete_as_regular_user(self, client, user_headers):
        """普通用户不能删除"""
        resp = client.delete("/api/users/2", headers=user_headers)
        assert resp.status_code == 403
