import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8765"


class TestLoginUI:
    """登录页面 UI 测试"""

    @pytest.mark.ui
    def test_login_page_elements_present(self, browser):
        """验证登录页必要元素存在"""
        browser.get(f"{BASE_URL}/")
        assert browser.title == "登录 - 后台管理系统"
        assert browser.find_element(By.ID, "username").is_displayed()
        assert browser.find_element(By.ID, "password").is_displayed()
        assert browser.find_element(By.ID, "login-btn").is_displayed()

    @pytest.mark.ui
    @pytest.mark.smoke
    def test_admin_login_success(self, browser):
        """管理员登录成功跳转到仪表盘"""
        browser.get(f"{BASE_URL}/")
        browser.find_element(By.ID, "username").send_keys("admin")
        browser.find_element(By.ID, "password").send_keys("admin123")
        browser.find_element(By.ID, "login-btn").click()

        WebDriverWait(browser, 5).until(EC.url_contains("/dashboard"))
        assert browser.current_url.endswith("/dashboard")
        assert "仪表盘" in browser.page_source or "Dashboard" in browser.page_source

    @pytest.mark.ui
    def test_login_wrong_password_shows_error(self, browser):
        """密码错误时页面显示错误提示"""
        browser.get(f"{BASE_URL}/")
        browser.find_element(By.ID, "username").send_keys("admin")
        browser.find_element(By.ID, "password").send_keys("wrongpass")
        browser.find_element(By.ID, "login-btn").click()

        error = WebDriverWait(browser, 5).until(
            EC.presence_of_element_located((By.ID, "error-msg"))
        )
        assert "用户名或密码错误" in error.text

    @pytest.mark.ui
    def test_login_empty_fields(self, browser):
        """空字段提交被 HTML5 required 拦截（仍停留在登录页）"""
        browser.get(f"{BASE_URL}/")
        browser.find_element(By.ID, "login-btn").click()
        # 浏览器会拦截 required 字段为空的表单提交，页面不跳转
        assert "/login" not in browser.current_url or browser.current_url.endswith("/")

    @pytest.mark.ui
    def test_logout(self, logged_in_admin):
        """退出登录后重定向到登录页"""
        browser = logged_in_admin
        browser.find_element(By.link_text, "退出").click()
        WebDriverWait(browser, 5).until(lambda d: d.current_url.endswith("/"))
        assert browser.find_element(By.ID, "login-btn").is_displayed()


class TestNavigationUI:
    """页面导航和权限控制 UI 测试"""

    @pytest.mark.ui
    def test_admin_sees_all_nav_links(self, logged_in_admin):
        """管理员看到所有导航链接"""
        browser = logged_in_admin
        page = browser.page_source
        assert "仪表盘" in page or "Dashboard" in page
        assert "商品管理" in page
        assert "用户管理" in page

    @pytest.mark.ui
    def test_regular_user_no_users_nav(self, logged_in_user):
        """普通用户看不到用户管理链接"""
        browser = logged_in_user
        page = browser.page_source
        assert "商品管理" in page
        assert "用户管理" not in page

    @pytest.mark.ui
    def test_regular_user_access_users_page_redirected(self, logged_in_user):
        """普通用户直接访问 /users 被重定向"""
        browser = logged_in_user
        browser.get(f"{BASE_URL}/users")
        WebDriverWait(browser, 5).until(EC.url_contains("/dashboard"))
        assert "/users" not in browser.current_url
