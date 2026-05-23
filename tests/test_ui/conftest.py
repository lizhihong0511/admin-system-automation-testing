import os
import threading
import time
import pytest

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# ── 后台服务（所有 UI 测试共享同一个进程） ──────────────────

_server_thread = None
BASE_URL = "http://127.0.0.1:8765"


def pytest_configure(config):
    """pytest 启动时在后台线程启动被测应用"""
    global _server_thread
    if _server_thread is not None:
        return

    os.environ["JWT_SECRET"] = "ui-test-secret"

    import uvicorn
    from app.database import init_db, seed_db
    from app.main import app

    init_db()
    seed_db()

    _server_thread = threading.Thread(
        target=uvicorn.run,
        kwargs={"app": app, "host": "127.0.0.1", "port": 8765, "log_level": "error"},
        daemon=True,
    )
    _server_thread.start()
    time.sleep(2)  # 等服务器就绪


# ── Selenium WebDriver ──────────────────────────────────

@pytest.fixture(scope="function")
def browser():
    """每个测试用例一个独立的浏览器实例"""
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
    driver.implicitly_wait(5)
    yield driver
    driver.quit()


@pytest.fixture
def logged_in_admin(browser):
    """已登录的 admin 浏览器"""
    browser.get(f"{BASE_URL}/")
    browser.find_element(By.ID, "username").send_keys("admin")
    browser.find_element(By.ID, "password").send_keys("admin123")
    browser.find_element(By.ID, "login-btn").click()
    WebDriverWait(browser, 5).until(EC.url_contains("/dashboard"))
    assert browser.current_url.endswith("/dashboard")
    return browser


@pytest.fixture
def logged_in_user(browser):
    """已登录的普通用户浏览器"""
    browser.get(f"{BASE_URL}/")
    browser.find_element(By.ID, "username").send_keys("testuser")
    browser.find_element(By.ID, "password").send_keys("test123")
    browser.find_element(By.ID, "login-btn").click()
    WebDriverWait(browser, 5).until(EC.url_contains("/dashboard"))
    return browser
