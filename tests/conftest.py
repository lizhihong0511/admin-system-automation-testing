import os
import pytest
from fastapi.testclient import TestClient

# 强制用测试数据库，避免污染开发数据
os.environ["JWT_SECRET"] = "test-secret-key"

from app.database import get_db, init_db, seed_db
from app.main import app


@pytest.fixture(autouse=True)
def reset_db(tmp_path, monkeypatch):
    """每个测试用例前重置数据库到初始状态（admin + testuser + 7 条示例商品）"""
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr("app.database.DB_PATH", db_path)
    from app import database
    database.DB_PATH = db_path
    init_db()
    seed_db()
    yield
    # 测试后清理
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_token(client):
    """获取 admin 用户的 token"""
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200
    return resp.json()["token"]


@pytest.fixture
def user_token(client):
    """获取普通用户 testuser 的 token"""
    resp = client.post("/api/auth/login", json={"username": "testuser", "password": "test123"})
    assert resp.status_code == 200
    return resp.json()["token"]


@pytest.fixture
def admin_headers(admin_token):
    return {"Cookie": f"token={admin_token}"}


@pytest.fixture
def user_headers(user_token):
    return {"Cookie": f"token={user_token}"}
